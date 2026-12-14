import React, {useEffect, useMemo, useRef, useState} from 'react';
import Layout from '@theme/Layout';
import Link from '@docusaurus/Link';
import {LEVELS, STATUSES, TIERS, modules, tracks, formatMinutes} from '@site/src/lib/catalog';
import {ModuleBadges} from '@site/src/components/Badges';
import {NOTES_MAX, PROGRESS_STATES, STORAGE_KEY, exportDoc, normaliseDoc, statusOf, useProgress} from '@site/src/lib/progress';

const KNOWN_IDS = new Set(modules.map((m) => m.id));
const stateById = Object.fromEntries(PROGRESS_STATES.map((s) => [s.id, s]));

function Legend() {
  return (
    <details className="aai-legend" open>
      <summary>Legend</summary>
      <dl>
        {TIERS.map((t) => (
          <div key={t.id}><dt><span className={`aai-badge aai-badge--tier-${t.id}`}>{t.label}</span></dt><dd>{t.help}</dd></div>
        ))}
        {STATUSES.map((s) => (
          <div key={s.id}><dt><span className={`aai-badge aai-badge--status-${s.id}`}>{s.label}</span></dt><dd>{s.help}</dd></div>
        ))}
        <div><dt><span className="aai-badge aai-badge--level">L100–L400</span></dt><dd>Level: 100 introductory to 400 expert.</dd></div>
        <div><dt><span className="aai-badge aai-badge--planned">Planned</span></dt><dd>Module page and notebook not published yet.</dd></div>
        {PROGRESS_STATES.map((s) => (
          <div key={s.id}><dt><span className={`aai-progress aai-progress--${s.id}`} aria-hidden="true">{s.symbol}</span> {s.label}</dt><dd>Your progress state.</dd></div>
        ))}
      </dl>
      <p className="aai-muted">Tip: add lines like <code>First: pilot dispute triage — owner: Ops lead</code> to any note. The report turns them into your roadmap.</p>
    </details>
  );
}

function ModuleCard({m, entry, onChange}) {
  const status = entry?.status || 'not-started';
  const notes = entry?.notes || '';
  const statusId = `status-${m.id}`;
  const notesId = `notes-${m.id}`;
  const countId = `count-${m.id}`;
  return (
    <li className={`aai-mcard aai-mcard--${status}`}>
      <div className="aai-mcard__head">
        <span className={`aai-progress aai-progress--${status}`} aria-hidden="true">{stateById[status].symbol}</span>
        <h4 className="aai-mcard__title">
          <Link to={m.docPath}><span className="aai-mcard__id">{m.id}</span> {m.title}</Link>
        </h4>
      </div>
      <ModuleBadges m={m} />
      <p className="aai-mcard__scenario">{m.fsiScenario}</p>
      <div className="aai-mcard__controls">
        <label htmlFor={statusId}>Status</label>
        <select id={statusId} value={status} onChange={(e) => onChange(m.id, {status: e.target.value})}>
          {PROGRESS_STATES.map((s) => (
            <option key={s.id} value={s.id}>{s.label}</option>
          ))}
        </select>
        <label htmlFor={notesId}>Notes</label>
        <textarea
          id={notesId}
          rows={2}
          maxLength={NOTES_MAX}
          value={notes}
          aria-describedby={countId}
          placeholder="What worked, what blocked you, what to do next"
          onChange={(e) => onChange(m.id, {notes: e.target.value})}
        />
        <span id={countId} className="aai-muted aai-count">{notes.length}/{NOTES_MAX}</span>
      </div>
    </li>
  );
}

export default function Workshop() {
  const {doc, ready, storageAvailable, update, replace} = useProgress();
  const [active, setActive] = useState(tracks[0].id);
  const [tier, setTier] = useState('all');
  const [stat, setStat] = useState('all');
  const [level, setLevel] = useState('all');
  const [message, setMessage] = useState('');
  const fileRef = useRef(null);
  const tabRefs = useRef({});

  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get('track');
    if (q && tracks.some((t) => t.id === q)) setActive(q);
  }, []);

  const visible = useMemo(
    () =>
      modules.filter(
        (m) =>
          m.track === active &&
          (tier === 'all' || m.tier === tier) &&
          (stat === 'all' || m.status === stat) &&
          (level === 'all' || String(m.level) === level),
      ),
    [active, tier, stat, level],
  );

  const totals = useMemo(() => {
    const done = modules.filter((m) => statusOf(doc, m.id) === 'done').length;
    const counts = Object.fromEntries(PROGRESS_STATES.map((s) => [s.id, 0]));
    modules.forEach((m) => {
      counts[statusOf(doc, m.id)] += 1;
    });
    return {done, counts};
  }, [doc]);

  function onTabKey(e, idx) {
    let next = null;
    if (e.key === 'ArrowRight') next = (idx + 1) % tracks.length;
    else if (e.key === 'ArrowLeft') next = (idx - 1 + tracks.length) % tracks.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = tracks.length - 1;
    if (next === null) return;
    e.preventDefault();
    setActive(tracks[next].id);
    tabRefs.current[tracks[next].id]?.focus();
  }

  function onExport() {
    const out = exportDoc(doc);
    setMessage(`Exported ${Object.keys(out.progress).length} module entries.`);
  }

  async function onImport(e) {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    try {
      const {doc: imported, errors} = normaliseDoc(JSON.parse(await file.text()), KNOWN_IDS);
      if (!imported) {
        setMessage(`Import failed: ${errors.join(' ')}`);
        return;
      }
      replace(imported);
      setMessage(`Imported ${Object.keys(imported.progress).length} module entries.${errors.length ? ` ${errors.join(' ')}` : ''}`);
    } catch (err) {
      setMessage(`Import failed: the file is not valid JSON (${err.message}).`);
    }
  }

  function onReset() {
    if (window.confirm('Clear all progress and notes stored in this browser? Export first if you want a copy.')) {
      replace({metadata: {version: 1, exportedAt: null, scope: 'all-tracks'}, progress: {}});
      setMessage('Progress cleared.');
    }
  }

  const activeTrack = tracks.find((t) => t.id === active);
  return (
    <Layout title="Workshop tracker" description="Track your progress through the workshop modules. Progress stays in your browser.">
      <main className="container aai-section">
        <h1>Workshop tracker</h1>
        <p>
          Mark each module as you work through it and keep short notes. Everything is stored in this browser only
          (<code>localStorage</code> key <code>{STORAGE_KEY}</code>). Export a JSON file to keep a copy or move to another machine.
        </p>
        {ready && !storageAvailable ? (
          <div className="alert alert--warning" role="alert">
            This browser is not saving your progress (storage is blocked or full). It is kept only until you close or reload
            this tab. Use <strong>Export JSON</strong> now to keep a copy.
          </div>
        ) : null}
        <p aria-live="polite" className="aai-overall">
          {ready ? (
            <>
              <strong>{totals.done}</strong> of {modules.length} modules done · {totals.counts['in-progress']} in progress ·{' '}
              {totals.counts.blocked} blocked · {totals.counts.skipped} skipped. <Link to="/report">View the report</Link>
            </>
          ) : (
            'Loading your progress…'
          )}
        </p>

        <div className="aai-toolbar" role="group" aria-label="Progress file">
          <button type="button" className="button button--primary" onClick={onExport}>Export JSON</button>
          <button type="button" className="button button--secondary" onClick={() => fileRef.current?.click()}>Import JSON</button>
          <input ref={fileRef} type="file" accept="application/json,.json" onChange={onImport} className="aai-visually-hidden" aria-label="Import progress JSON file" data-testid="import-input" />
          <button type="button" className="button button--outline button--secondary" onClick={onReset}>Reset</button>
          <span role="status" className="aai-message">{message}</span>
        </div>

        <Legend />

        <div className="aai-filters" role="group" aria-label="Filters">
          <label>Tier{' '}
            <select value={tier} onChange={(e) => setTier(e.target.value)}>
              <option value="all">All tiers</option>
              {TIERS.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
            </select>
          </label>
          <label>Status{' '}
            <select value={stat} onChange={(e) => setStat(e.target.value)}>
              <option value="all">GA and Preview</option>
              {STATUSES.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
            </select>
          </label>
          <label>Level{' '}
            <select value={level} onChange={(e) => setLevel(e.target.value)}>
              <option value="all">All levels</option>
              {LEVELS.map((l) => <option key={l} value={String(l)}>{l}</option>)}
            </select>
          </label>
        </div>

        <div role="tablist" aria-label="Tracks" className="aai-tabs">
          {tracks.map((t, idx) => {
            const done = t.moduleIds.filter((id) => statusOf(doc, id) === 'done').length;
            const selected = t.id === active;
            return (
              <button
                key={t.id}
                ref={(el) => (tabRefs.current[t.id] = el)}
                role="tab"
                type="button"
                id={`tab-${t.id}`}
                aria-selected={selected}
                aria-controls={`panel-${t.id}`}
                tabIndex={selected ? 0 : -1}
                className={`aai-tab ${selected ? 'aai-tab--active' : ''}`}
                onClick={() => setActive(t.id)}
                onKeyDown={(e) => onTabKey(e, idx)}>
                <span className="aai-tab__id">{t.id}</span> {t.name}
                <span className="aai-tab__count">{ready ? `${done}/${t.moduleCount}` : t.moduleCount}</span>
              </button>
            );
          })}
        </div>

        <section role="tabpanel" id={`panel-${active}`} aria-labelledby={`tab-${active}`} tabIndex={0} className="aai-panel">
          <h2>{activeTrack.id} · {activeTrack.name}</h2>
          <p>{activeTrack.summary} <Link to={activeTrack.docPath}>Track guide</Link></p>
          {activeTrack.blocks.map((b) => {
            const ms = visible.filter((m) => m.block === b.id);
            if (!ms.length) return null;
            return (
              <div key={b.id} className="aai-block">
                <h3>{b.name} <span className="aai-muted">({formatMinutes(ms.reduce((s, m) => s + m.timeMinutes, 0))})</span></h3>
                <ul className="aai-mcards">
                  {ms.map((m) => (
                    <ModuleCard key={m.id} m={m} entry={doc.progress[m.id]} onChange={update} />
                  ))}
                </ul>
              </div>
            );
          })}
          {!visible.length ? <p>No modules in this track match the filters.</p> : null}
        </section>
      </main>
    </Layout>
  );
}
