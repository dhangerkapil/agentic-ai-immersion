import React from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import {moduleById} from '@site/src/lib/catalog';

// Skeleton from C1. Task C2 owns the content of this page (delivery detail, timings, checklists).
const STEPS = [
  {
    id: 'prepare',
    title: '1. Prepare',
    items: [
      <>Hold a 30-minute scoping call: pick the format (Core, Standard or Deep dive) and the tracks.</>,
      <>Run the <Link to={moduleById['T0-01'].docPath}>readiness check</Link> and share the results one to two weeks before the event.</>,
      <>Read the <Link to="/docs/workshop-guide">workshop guide</Link> and assign the roles.</>,
    ],
  },
  {
    id: 'run',
    title: '2. Run',
    items: [
      <>Open the <Link to="/workshop">workshop tracker</Link> and work through the tracks in order.</>,
      <>Each module page has steps, a validation cell, a facilitator runbook and cleanup.</>,
      <>Mark modules as blocked with a note so the facilitator can help.</>,
    ],
  },
  {
    id: 'roadmap',
    title: '3. Build your roadmap',
    items: [
      <>Write <code>First:</code>, <code>Then:</code> and <code>Next:</code> lines in your notes, with owners.</>,
      <>Open the <Link to="/report">progress report</Link> to see your roadmap, then print it or export the JSON.</>,
      <>Move the items into your own backlog tool after the closeout.</>,
    ],
  },
];

export default function Plan() {
  return (
    <Layout title="Plan" description="Prepare, run and build your roadmap.">
      <main className="container aai-section">
        <h1>Plan your workshop</h1>
        <p>Three steps: prepare the environment and the people, run the tracks, and leave with a roadmap you own.</p>
        <ol className="aai-strip aai-strip--plan">
          {STEPS.map((s) => (
            <li key={s.id} aria-labelledby={`plan-${s.id}`}>
              <h2 id={`plan-${s.id}`}>{s.title}</h2>
              <ul>
                {s.items.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      </main>
    </Layout>
  );
}
