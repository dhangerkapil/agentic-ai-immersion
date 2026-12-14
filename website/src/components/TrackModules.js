import React from 'react';
import Link from '@docusaurus/Link';
import {modules, trackById, formatHours, formatMinutes} from '@site/src/lib/catalog';
import {ModuleBadges} from './Badges';

/** Table of a track's modules, grouped by block. */
export default function TrackModules({track}) {
  const t = trackById[track];
  if (!t) return null;
  return (
    <>
      {t.blocks.map((b) => {
        const ms = modules.filter((m) => m.block === b.id);
        if (!ms.length) return null;
        return (
          <section key={b.id} aria-labelledby={`block-${b.id}`}>
            <h3 id={`block-${b.id}`}>
              {b.name} <span className="aai-muted">({formatMinutes(ms.reduce((s, m) => s + m.timeMinutes, 0))})</span>
            </h3>
            <table className="aai-table">
              <thead>
                <tr>
                  <th scope="col">Module</th>
                  <th scope="col">FSI scenario</th>
                  <th scope="col">Tier, status, level, time</th>
                </tr>
              </thead>
              <tbody>
                {ms.map((m) => (
                  <tr key={m.id}>
                    <td><Link to={m.docPath}><strong>{m.id}</strong> {m.title}</Link></td>
                    <td>{m.fsiScenario}</td>
                    <td><ModuleBadges m={m} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        );
      })}
    </>
  );
}

export function TrackSummary({track}) {
  const t = trackById[track];
  if (!t) return null;
  return (
    <p className="aai-track-summary">
      <strong>{t.moduleCount}</strong> modules · <strong>{formatHours(t.timeMinutes)}</strong> in total
      ({formatHours(t.coreTimeMinutes)} core) · {t.tiers.core} Core, {t.tiers.elective} Elective, {t.tiers.demo} Demo ·{' '}
      {t.availableCount} available now
    </p>
  );
}
