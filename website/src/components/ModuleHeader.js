import React from 'react';
import Link from '@docusaurus/Link';
import {moduleById, trackById, formatMinutes} from '@site/src/lib/catalog';
import {AvailabilityBadge, StatusBadge, TierBadge} from './Badges';

const REPO_BLOB = 'https://github.com/dhangerkapil/agentic-ai-immersion/blob/main';
const REPO_TREE = 'https://github.com/dhangerkapil/agentic-ai-immersion/tree/main';

/** Module page header, rendered from data/modules/<id>.json so the page and the tracker never disagree. */
export default function ModuleHeader({id}) {
  const m = moduleById[id];
  if (!m) return <p className="aai-error">Unknown module {id}. Add data/modules/{id}.json.</p>;
  const t = trackById[m.track];
  const emptyReadiness = m.availability === 'available' ? 'No readiness checks listed' : 'Readiness IDs to be mapped';
  return (
    <div className="aai-module-header" role="group" aria-label={`Module ${m.id} summary`}>
      <dl>
        <div><dt>Track</dt><dd><Link to={t.docPath}>{t.id} · {t.name}</Link></dd></div>
        <div><dt>Time</dt><dd>{formatMinutes(m.timeMinutes)}</dd></div>
        <div><dt>Level</dt><dd>{m.level}</dd></div>
        <div><dt>Tier</dt><dd><TierBadge tier={m.tier} />{m.tierNote ? <span className="aai-note"> {m.tierNote}</span> : null}</dd></div>
        <div><dt>Status</dt><dd><StatusBadge status={m.status} />{m.statusNote ? <span className="aai-note"> {m.statusNote}</span> : null} <AvailabilityBadge availability={m.availability} /></dd></div>
        <div><dt>Last validated</dt><dd>{m.lastValidated || 'Not yet validated'}</dd></div>
        <div>
          <dt>Requires</dt>
          <dd>{m.requires.length ? m.requires.map((r) => <code key={r}>{r}</code>).reduce((a, b) => [a, ' ', b]) : emptyReadiness}</dd>
        </div>
        {m.dependencies.length ? (
          <div>
            <dt>Do first</dt>
            <dd>
              {m.dependencies.map((d) => (
                <Link key={d} to={moduleById[d]?.docPath} className="aai-dep">{d}</Link>
              ))}
            </dd>
          </div>
        ) : null}
        {m.notebooks.length ? (
          <div>
            <dt>{m.notebooks.some((n) => n.endsWith('.ipynb')) ? 'Notebooks' : 'Folders'}</dt>
            <dd>
              <ul className="aai-paths">
                {m.notebooks.map((n) => (
                  <li key={n}>
                    {m.availability === 'available' ? (
                      <a href={`${n.endsWith('.ipynb') ? REPO_BLOB : REPO_TREE}/${n}`}><code>{n}</code></a>
                    ) : (
                      <code>{n}</code>
                    )}
                  </li>
                ))}
              </ul>
            </dd>
          </div>
        ) : null}
      </dl>
    </div>
  );
}
