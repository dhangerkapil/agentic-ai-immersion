import React from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import {moduleById} from '@site/src/lib/catalog';

const GUIDE = '/docs/workshop-guide';
const DELIVERY = `${GUIDE}/delivery-guide`;

const STEPS = [
  {
    id: 'prepare',
    title: '1. Prepare',
    when: 'Two to four weeks before',
    items: [
      <>
        Hold a 30-minute scoping call. Agree the use case and its owner, the format (
        <Link to={`${DELIVERY}#agendas`}>Core, Standard or Deep dive</Link>), the tracks and the attendee list.
      </>,
      <>
        Assign the <Link to={`${DELIVERY}#roles`}>roles</Link>: delivery lead, facilitator, proctors, track SMEs, scribe and
        executive sponsor.
      </>,
      <>
        Create a dedicated Foundry project, model deployments and role assignments using the{' '}
        <Link to={`${DELIVERY}#prerequisites-and-permissions-checklist`}>prerequisites checklist</Link>.
      </>,
      <>
        Run the <Link to={moduleById['T0-01'].docPath}>readiness check</Link>, fix failures, and share the results (with
        identifiers masked) one to two weeks before the event.
      </>,
      <>Run every scheduled module yourself the day before, in the same region and subscription.</>,
    ],
    done: 'Every check a scheduled Core module needs passes, and every attendee can sign in.',
  },
  {
    id: 'run',
    title: '2. Run',
    when: 'The workshop days',
    items: [
      <>Open with a 45-minute kickoff: the sponsor states the goal, then a quick sign-in check.</>,
      <>
        Attendees open the <Link to="/workshop">workshop tracker</Link> and work through the modules on the agenda.
      </>,
      <>
        For each module: explain why it matters, run the notebook, validate, discuss, clean up. Facilitators follow the
        runbook on each module page and the <Link to={`${GUIDE}/facilitation`}>facilitation guide</Link>.
      </>,
      <>Mark a module Blocked with a note instead of waiting. Proctors watch for it.</>,
      <>
        The scribe records decisions, open questions and roadmap ideas. Use the{' '}
        <Link to={`${DELIVERY}#troubleshooting-runbook`}>troubleshooting runbook</Link> for common errors.
      </>,
    ],
    done: 'Modules are Done or Skipped with a reason, and blockers have owners.',
  },
  {
    id: 'roadmap',
    title: '3. Build your roadmap',
    when: 'The last 90 minutes, then after the event',
    items: [
      <>
        In <Link to={moduleById['T8-01'].docPath}>T8-01</Link>, write <code>First:</code>, <code>Then:</code> and{' '}
        <code>Next:</code> lines in your tracker notes, each with an owner.
      </>,
      <>
        Open the <Link to="/report">progress report</Link> to see the roadmap, then print it and export the JSON.
      </>,
      <>Close out: review open blockers, run the feedback survey and agree a follow-up date.</>,
      <>Move the roadmap items into your own backlog tool and review them at the follow-up.</>,
    ],
    done: 'Every roadmap item has an owner and a next step, and the survey is complete.',
  },
];

export default function Plan() {
  return (
    <Layout title="Plan" description="Prepare, run and build your roadmap.">
      <main className="container aai-section">
        <h1>Plan your workshop</h1>
        <p>
          Three steps: prepare the environment and the people, run the tracks, and leave with a roadmap you own. The{' '}
          <Link to={DELIVERY}>delivery guide</Link> has the full engagement model, agendas and checklists.
        </p>
        <ol className="aai-strip aai-strip--plan">
          {STEPS.map((s) => (
            <li key={s.id} aria-labelledby={`plan-${s.id}`}>
              <h2 id={`plan-${s.id}`}>{s.title}</h2>
              <p className="aai-muted">{s.when}</p>
              <ul>
                {s.items.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
              <p>
                <strong>Done when:</strong> {s.done}
              </p>
            </li>
          ))}
        </ol>
        <h2>Pick a format</h2>
        <table className="aai-table">
          <thead>
            <tr>
              <th scope="col">Format</th>
              <th scope="col">Length</th>
              <th scope="col">Best for</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">
                <Link to={`${DELIVERY}#core-1-day`}>Core</Link>
              </th>
              <td>1 day</td>
              <td>A first look: one module from most tracks and a roadmap.</td>
            </tr>
            <tr>
              <th scope="row">
                <Link to={`${DELIVERY}#standard-2-days`}>Standard</Link>
              </th>
              <td>2 days</td>
              <td>A team that will build a prototype and needs evaluation and security too.</td>
            </tr>
            <tr>
              <th scope="row">
                <Link to={`${DELIVERY}#deep-dive-3-to-4-days`}>Deep dive</Link>
              </th>
              <td>3 to 4 days</td>
              <td>A platform team that wants the full Core path and selected electives.</td>
            </tr>
          </tbody>
        </table>
        <p>
          Questions? See the <Link to="/docs/faq/general">general FAQ</Link> and the{' '}
          <Link to="/docs/faq/instructor">instructor FAQ</Link>.
        </p>
      </main>
    </Layout>
  );
}
