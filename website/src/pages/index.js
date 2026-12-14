import React from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import catalog, {formatHours, moduleById, trackById} from '@site/src/lib/catalog';

const ROLES = [
  {role: 'Developers and AI engineers', what: 'Build agents, tools, workflows and hosted agents hands-on in every track.'},
  {role: 'Solution and cloud architects', what: 'Choose the patterns for knowledge, orchestration, identity, networking and hosting.'},
  {role: 'Risk, security and compliance leads', what: 'See how evaluations, red-teaming, guardrails, agent identity and audit work in practice.'},
  {role: 'Platform and operations teams', what: 'Ship with CI/CD and evaluation gates, trace in production, and control cost.'},
  {role: 'Product owners and business sponsors', what: 'Shape a First / Then / Next roadmap for your own use case on the last track.'},
];

// Scenario gallery: each card names the modules that teach it, from module data.
const SCENARIOS = [
  {domain: 'Banking', story: 'Contoso Bank: cited credit-policy answers and a financial services advisor.', modules: ['T1-01', 'T2-01', 'T2-04']},
  {domain: 'Payments', story: 'Woodgrove Bank: guardrails on a payments agent and egress limited to three domains.', modules: ['T5-01', 'T5-06', 'T7-02']},
  {domain: 'Lending', story: 'A lending advisor delegates to a risk reviewer over A2A; credit-limit workflows with a human approver.', modules: ['T3-02', 'T3-06', 'T6-07']},
  {domain: 'Insurance', story: 'Fabrikam Insurance: claims workflows, claims tools on MCP, and first-notice-of-loss voice intake.', modules: ['T3-03', 'T1-06', 'T7-05']},
  {domain: 'Capital markets', story: 'Adverse-media and market research with scoped web search, and investment-research agents.', modules: ['T1-04', 'T3-06', 'T4-01']},
  {domain: 'Wealth', story: 'Caldova Financial: a wealth advisor that remembers a client profile without storing PII.', modules: ['T2-04', 'T1-11', 'T6-03']},
];

function ActionButton({to, primary, children, describedBy}) {
  return (
    <Link className={`button button--lg ${primary ? 'button--primary' : 'button--secondary'} aai-action`} to={to} aria-describedby={describedBy}>
      {children}
    </Link>
  );
}

export default function Home() {
  const {totals, tracks} = catalog;
  const hero = useBaseUrl('/img/diagrams/hub-hero.svg');
  const arch = useBaseUrl('/img/diagrams/workshop-architecture.svg');
  const readiness = moduleById['T0-01'];
  return (
    <Layout
      title="Hub"
      description="Agentic AI Immersion: a hands-on community workshop to build, evaluate, secure and ship AI agents for financial services.">
      <header className="aai-hero">
        <div className="container">
          <h1 className="aai-hero__title">Agentic AI Immersion</h1>
          <p className="aai-hero__lead">
            Build, evaluate, secure and ship AI agents for a fictional bank and insurer, with Microsoft Foundry and Agent Framework,
            in hands-on notebooks you keep.
          </p>
          <div className="aai-hero__actions">
            <ActionButton to={readiness.docPath} primary describedBy="act-readiness">Run the readiness check</ActionButton>
            <ActionButton to="/workshop" describedBy="act-tracker">Open the workshop tracker</ActionButton>
            <ActionButton to="/docs/workshop-guide" describedBy="act-guide">Read the workshop guide</ActionButton>
          </div>
          <ul className="aai-hero__help">
            <li id="act-readiness">Readiness check: confirm your Python, Azure sign-in, model deployments and roles before day one.</li>
            <li id="act-tracker">Tracker: mark modules as you go. Progress stays in your browser.</li>
            <li id="act-guide">Guide: the delivery guide and one page per module.</li>
          </ul>
        </div>
      </header>

      <main>
        <section className="aai-banner" aria-labelledby="whats-new">
          <div className="container">
            <h2 id="whats-new" className="aai-banner__title">What's new: Ignite 2026</h2>
            <p>
              The workshop now targets azure-ai-projects 2.12 and Agent Framework 1.27, and adds new modules on Web IQ, Foundry IQ,
              toolboxes, evaluations and optimization, agent identity, AI gateways, FinOps and more. See the{' '}
              <Link to="/docs/workshop-guide/ignite-2026-coverage">Ignite 2026 coverage</Link> page for what maps where.
            </p>
          </div>
        </section>

        <section className="container aai-section" aria-labelledby="journey">
          <h2 id="journey">Prepare → Run → Build your roadmap</h2>
          <ol className="aai-strip">
            <li>
              <h3>1. Prepare</h3>
              <p>Agree scope and agenda, run the readiness check, and share results one to two weeks before the event.</p>
            </li>
            <li>
              <h3>2. Run</h3>
              <p>Work through the tracks in facilitated sessions. Each module has steps, a validation cell and a cleanup cell.</p>
            </li>
            <li>
              <h3>3. Build your roadmap</h3>
              <p>Use your notes to build a First / Then / Next roadmap for your own use case, then export it.</p>
            </li>
          </ol>
          <p><Link to="/plan">See the full plan</Link></p>
          <img className="aai-diagram" src={hero} alt="Attendee journey in three panels: Prepare (readiness check and Plan), Run (nine tracks T0 to T8), and Build your roadmap (progress tracker, report, and a First / Then / Next roadmap)." width="1200" height="400" />
        </section>

        <section className="container aai-section" aria-labelledby="tracks">
          <h2 id="tracks">Tracks</h2>
          <p>
            {tracks.length} tracks · {totals.modules} modules · {formatHours(totals.timeMinutes)} of content ·{' '}
            {totals.tiers.core} Core, {totals.tiers.elective} Elective, {totals.tiers.demo} Demo. Core modules run on a standard Foundry
            project; a one-day event picks a subset of them (see the <Link to="/plan">Plan</Link>), and longer formats add
            more Core modules and electives.
          </p>
          <ul className="aai-tiles">
            {tracks.map((t) => (
              <li key={t.id} className="aai-tile">
                <Link to={t.docPath} className="aai-tile__link">
                  <span className="aai-tile__id">{t.id}</span>
                  <span className="aai-tile__name">{t.name}</span>
                </Link>
                <p className="aai-tile__summary">{t.summary}</p>
                <p className="aai-tile__stats">
                  <span>{t.moduleCount} modules</span>
                  <span>{formatHours(t.timeMinutes)}</span>
                </p>
                <p className="aai-tile__tiers" aria-label={`${t.tiers.core} Core, ${t.tiers.elective} Elective, ${t.tiers.demo} Demo`}>
                  <span className="aai-badge aai-badge--tier-core">{t.tiers.core} Core</span>
                  <span className="aai-badge aai-badge--tier-elective">{t.tiers.elective} Elective</span>
                  <span className="aai-badge aai-badge--tier-demo">{t.tiers.demo} Demo</span>
                </p>
              </li>
            ))}
          </ul>
        </section>

        <section className="container aai-section" aria-labelledby="audience">
          <h2 id="audience">Who should attend</h2>
          <p>A financial services team of 8 to 30 people who will build or approve agents. Mix roles so decisions get made in the room.</p>
          <table className="aai-table">
            <thead>
              <tr><th scope="col">Role</th><th scope="col">What they get</th></tr>
            </thead>
            <tbody>
              {ROLES.map((r) => (
                <tr key={r.role}><td>{r.role}</td><td>{r.what}</td></tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="container aai-section" aria-labelledby="scenarios">
          <h2 id="scenarios">FSI scenario gallery</h2>
          <p>Every module uses fictional companies and synthetic data.</p>
          <ul className="aai-gallery">
            {SCENARIOS.map((s) => (
              <li key={s.domain} className="aai-card">
                <h3>{s.domain}</h3>
                <p>{s.story}</p>
                <p className="aai-card__links">
                  {s.modules.map((id) => (
                    <Link key={id} to={moduleById[id].docPath} title={moduleById[id].title}>
                      {id} {moduleById[id].title}
                    </Link>
                  ))}
                </p>
              </li>
            ))}
          </ul>
        </section>

        <section className="container aai-section" aria-labelledby="architecture">
          <h2 id="architecture">How it fits together</h2>
          <p>
            You work in notebooks on your laptop or in the dev container. They call one Foundry project with Microsoft Entra ID sign-in,
            so there are no API keys. Traces go to Application Insights. This site is static: your progress never leaves your browser.
          </p>
          <img
            className="aai-diagram"
            src={arch}
            width="1200"
            height="900"
            alt="Workshop architecture. Left: the attendee laptop or dev container with Jupyter notebooks and the readiness check script, and the browser-only workshop site whose tracker saves progress in browser storage. Middle: one Microsoft Foundry project with agents, hosted agents, model deployments, a model router, evaluations, memory and toolboxes. Microsoft Entra ID provides keyless sign-in with az login, and managed identity for hosted agents. Right: Azure AI Search for Foundry IQ knowledge bases, Azure Storage, and Application Insights receiving OpenTelemetry traces. Bottom: optional electives such as API Management as an AI gateway, Fabric, Cosmos DB, Azure SQL, Container Apps sandboxes, and Microsoft 365 and Teams."
          />
          <p><a href={arch}>Open the architecture diagram at full size</a></p>
        </section>
      </main>
    </Layout>
  );
}
