# Payments-operations egress probe — Foundry Hosted Agent (RESPONSES protocol), module T5-06
"""Foundry hosted agent with one tool, ``egress_probe``, used to test a network egress guardrail.

Contoso Bank's payments-operations agent may reach only approved market-data hosts. The
platform enforces that with an RAI policy ``egressPolicy`` attached to the agent version
(``rai_config.rai_policy_name``); this code contains no allow-list of its own. The tool makes
one HTTPS GET and reports the status code, so the notebook can see what the egress proxy did:
in Audit mode every request goes through (and is logged); in Enforced mode a denied host gets
HTTP 403 from the proxy.

TLS: the hosted runtime inspects HTTPS and injects its proxy CA into the sandbox trust bundle
(``SSL_CERT_FILE``). The tool keeps certificate verification on and reads that bundle at call
time; it never pins or stores the CA.

Required environment variables:
    FOUNDRY_PROJECT_ENDPOINT        Foundry project endpoint (auto-injected when hosted)
    AZURE_AI_MODEL_DEPLOYMENT_NAME  Chat model deployment name (GPT 6.1 or later, from .env)

Learn: https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails
"""
from __future__ import annotations

import json
import logging
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("payments-egress-probe")

INSTRUCTIONS = """\
You are Contoso Bank's payments-operations connectivity checker. When the user gives you URLs,
call the egress_probe tool exactly once for each URL, in the order given. Then reply with one line
per URL in the form `<host> -> <status>` and nothing else. Never invent a status: report only what
the tool returned. Do not call any other URL.
"""


def _tls_context() -> ssl.SSLContext:
    """Verify certificates against the runtime-provided bundle (or the system store locally)."""
    cafile = os.environ.get("SSL_CERT_FILE") or None
    return ssl.create_default_context(cafile=cafile)


def egress_probe(url: str) -> str:
    """Make one HTTPS GET to the URL and return JSON with the host, HTTP status and any error.

    Args:
        url: An https:// URL to test. Only GET is used; the body is not returned.
    """
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return json.dumps({"url": url, "host": parsed.hostname, "status": None, "error": "only https URLs are probed"})
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "contoso-egress-probe/1.0"})
    result = {"url": url, "host": parsed.hostname, "status": None, "error": None}
    try:
        with urllib.request.urlopen(request, timeout=20, context=_tls_context()) as response:  # noqa: S310 (https only)
            result["status"] = response.status
    except urllib.error.HTTPError as exc:  # e.g. 403 from the egress proxy in Enforced mode
        result["status"] = exc.code
    except (urllib.error.URLError, OSError) as exc:
        result["error"] = f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"[:300]
    logger.info("egress_probe %s -> %s %s", result["host"], result["status"], result["error"] or "")
    return json.dumps(result)


def build_agent() -> Agent:
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )
    return Agent(client=client, instructions=INSTRUCTIONS, tools=[egress_probe], default_options={"store": False})


def main() -> None:
    logger.info("Payments egress probe starting — Responses protocol | model=%s", os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"])
    ResponsesHostServer(build_agent()).run()


if __name__ == "__main__":
    main()
