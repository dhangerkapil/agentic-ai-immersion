import React, {useMemo} from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import {moduleById, modules, tracks} from '@site/src/lib/catalog';
import {PROGRESS_STATES, exportDoc, roadmapFromNotes, statusOf, useProgress} from '@site/src/lib/progress';

const PHASES = [
  {id: 'first', label: 'First', help: 'Next 30 days: low-risk steps you can start now.'},
  {id: 'then', label: 'Then', help: 'Next quarter: needs a decision, budget or another team.'},
  {id: 'next', label: 'Next', help: '6 to 12 months: depends on earlier steps.'},
];

function pct(n, d) {
  return d ? Math.round((n / d) * 100) : 0;
}

export default function Report() {
  const {doc, ready, storageAvailable} = useProgress();
  const rows = useMemo(
    () =>
      tracks.map((t) => {
        const ids = t.moduleIds;
        const counts = Object.fromEntries(PROGRESS_STATES.map((s) => [s.id, 0]));
        ids.forEach((id) => {
          counts[statusOf(doc, id)] += 1;
        });
        const inScope = ids.length - counts.skipped;
        return {t, counts, inScope, percent: pct(counts.done, inScope)};
      }),
    [doc],
  );
  const blocked = modules.filter((m) => statusOf(doc, m.id) === 'blocked');
  const roadmap = useMemo(() => roadmapFromNotes(doc), [doc]);
  const totalDone = rows.reduce((s, r) => s + r.counts.done, 0);
  const totalScope = rows.reduce((s, r) => s + r.inScope, 0);

  return (
    <Layout title="Progress report" description="Your workshop progress and your bring-your-own-use-case roadmap.">
      <main className="container aai-section aai-report">
        <h1>Progress report</h1>
        <p>
          Built from the progress stored in this browser. Update it in the <Link to="/workshop">workshop tracker</Link>. Print this page or
          save it as PDF to share it.
        </p>
        <div className="aai-toolbar aai-noprint">
          <button type="button" className="button button--primary" onClick={() => window.print()}>Print or save as PDF</button>
          <button type="button" className="button button--secondary" onClick={() => exportDoc(doc, 'report')}>Export JSON</button>
        </div>
        {!ready ? <p>Loading your progress…</p> : null}
        {ready && !storageAvailable ? (
          <div className="alert alert--warning" role="alert">
            This browser is not saving your progress (storage is blocked or full). It is kept only until you close or reload
            this tab. Use <strong>Export JSON</strong> now to keep a copy.
          </div>
        ) : null}

        <h2 id="completion">Completion by track</h2>
        <p>
          Overall: <strong>{totalDone}</strong> of {totalScope} modules in scope done ({pct(totalDone, totalScope)}%). Skipped modules are
          out of scope.
        </p>
        <div className="aai-report__table-scroll" role="region" aria-labelledby="completion" tabIndex={0}>
          <table className="aai-table">
            <thead>
              <tr>
                <th scope="col">Track</th>
                <th scope="col">Done</th>
                <th scope="col">In progress</th>
                <th scope="col">Blocked</th>
                <th scope="col">Skipped</th>
                <th scope="col">Completion</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({t, counts, inScope, percent}) => (
                <tr key={t.id}>
                  <th scope="row"><Link to={t.docPath}>{t.id} {t.name}</Link></th>
                  <td>{counts.done}/{inScope}</td>
                  <td>{counts['in-progress']}</td>
                  <td>{counts.blocked}</td>
                  <td>{counts.skipped}</td>
                  <td>
                    <div className="aai-bar" role="img" aria-label={`${percent}% complete`}>
                      <span style={{width: `${percent}%`}} />
                    </div>
                    <span className="aai-muted"> {percent}%</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h2 id="blocked">Blocked items</h2>
        {blocked.length ? (
          <ul className="aai-blocked">
            {blocked.map((m) => (
              <li key={m.id}>
                <Link to={m.docPath}><strong>{m.id}</strong> {m.title}</Link>
                <p>{doc.progress[m.id]?.notes || <em>No notes. Add what blocked you in the tracker.</em>}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p>Nothing is marked blocked.</p>
        )}

        <h2 id="roadmap">Your use-case roadmap</h2>
        <p>
          This roadmap comes from your notes. Any note line that starts with <code>First:</code>, <code>Then:</code> or <code>Next:</code>{' '}
          becomes an item; end it with <code>owner: name</code> to assign it. The{' '}
          <Link to={moduleById['T8-01'].docPath}>T8-01 bring-your-own-use-case</Link> module walks you through writing them.
        </p>
        <div className="aai-roadmap">
          {PHASES.map((p) => (
            <section key={p.id} aria-labelledby={`phase-${p.id}`} className="aai-roadmap__col">
              <h3 id={`phase-${p.id}`}>{p.label}</h3>
              <p className="aai-muted">{p.help}</p>
              {roadmap[p.id].length ? (
                <ol>
                  {roadmap[p.id].map((item, i) => (
                    <li key={`${item.moduleId}-${i}`}>
                      {item.text}
                      <span className="aai-muted">
                        {' '}({item.owner ? `owner: ${item.owner}; ` : 'no owner yet; '}from {item.moduleId})
                      </span>
                    </li>
                  ))}
                </ol>
              ) : (
                <p><em>No items yet.</em></p>
              )}
            </section>
          ))}
        </div>
      </main>
    </Layout>
  );
}
