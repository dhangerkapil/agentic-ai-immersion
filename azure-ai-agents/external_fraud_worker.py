"""Synthetic external fraud runtime for T3-05 (no production action).

Receives a W3C trace carrier and a synthetic payment over stdin, emits one JSON
receipt, and optionally exports its span using Entra-authenticated Azure Monitor.
The same script can run in a separate approved environment; this lab executes
it as an isolated local process and does not claim an on-premises deployment.
"""
import json
import os
import sys

from azure.identity import AzureCliCredential
from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


class ExportReceipt(SpanExporter):
    def __init__(self, delegate):
        self.delegate = delegate
        self.results = []

    def export(self, spans):
        result = self.delegate.export(spans)
        self.results.append(result.name)
        return result

    def shutdown(self):
        self.delegate.shutdown()


def score_payment(payment):
    assert set(payment) == {'case_id', 'amount', 'velocity', 'synthetic'}
    assert payment['synthetic'] is True and payment['case_id'].startswith('SYN-')
    assert type(payment['amount']) is int and 0 <= payment['amount'] <= 1000000
    assert type(payment['velocity']) is int and 0 <= payment['velocity'] <= 100
    score = min(100, (50 if payment['amount'] >= 10000 else 10) + (30 if payment['velocity'] >= 3 else 0))
    return {'case_id': payment['case_id'], 'score': score, 'decision': 'review' if score >= 70 else 'clear'}


def main():
    envelope = json.load(sys.stdin)
    assert set(envelope) == {'agent_name', 'run_id', 'carrier', 'payment'}
    assert envelope['agent_name'].startswith('aai-external-')
    connection_string = os.environ.get('APPLICATIONINSIGHTS_CONNECTION_STRING')
    credential = AzureCliCredential(tenant_id=os.getenv('AZURE_TENANT_ID') or os.getenv('TENANT_ID', ''), process_timeout=90) if connection_string else None
    memory = InMemorySpanExporter()
    provider = TracerProvider(resource=Resource.create({'service.name': 'aai-fraud-worker'}))
    trace.set_tracer_provider(provider)
    assert trace.get_tracer_provider() is provider, 'Worker requires a fresh process'
    provider.add_span_processor(SimpleSpanProcessor(memory))
    exported = None
    if connection_string:
        exported = ExportReceipt(AzureMonitorTraceExporter(
            connection_string=connection_string, credential=credential,
            disable_offline_storage=True,
        ))
        provider.add_span_processor(SimpleSpanProcessor(exported))
    try:
        parent = TraceContextTextMapPropagator().extract(envelope['carrier'])
        tracer = provider.get_tracer('aai.external.fraud', '1.0')
        with tracer.start_as_current_span('invoke_agent synthetic_fraud', context=parent, kind=SpanKind.SERVER) as span:
            span.set_attribute('gen_ai.agent.id', envelope['agent_name'])
            span.set_attribute('gen_ai.agent.name', envelope['agent_name'])
            span.set_attribute('gen_ai.operation.name', 'invoke_agent')
            span.set_attribute('aai.run_id', envelope['run_id'])
            span.set_attribute('aai.synthetic', True)
            decision = score_payment(envelope['payment'])
            span.set_attribute('aai.decision', decision['decision'])
        provider.force_flush(timeout_millis=15000)
        spans = memory.get_finished_spans()
        assert len(spans) == 1 and spans[0].parent is not None and spans[0].parent.is_remote
        receipt = {
            **decision, 'trace_id': format(spans[0].context.trace_id, '032x'),
            'span_id': format(spans[0].context.span_id, '016x'),
            'parent_span_id': format(spans[0].parent.span_id, '016x'),
            'agent_id': spans[0].attributes['gen_ai.agent.id'],
            'export_results': exported.results if exported else [],
        }
        print(json.dumps(receipt))
    finally:
        try:
            provider.shutdown()
        finally:
            if credential:
                credential.close()


if __name__ == '__main__':
    main()
