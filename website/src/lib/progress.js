// Browser-only progress store. Nothing leaves the browser: no backend, no telemetry.
// localStorage key "aai-progress-v1" holds the same shape as the export file:
//   {metadata: {version, exportedAt, scope}, progress: {<moduleId>: {status, notes, updatedAt}}}
import {useCallback, useEffect, useState} from 'react';

export const STORAGE_KEY = 'aai-progress-v1';
export const FORMAT_VERSION = 1;
export const NOTES_MAX = 1000;

export const PROGRESS_STATES = [
  {id: 'not-started', label: 'Not started', symbol: '○'},
  {id: 'in-progress', label: 'In progress', symbol: '◐'},
  {id: 'done', label: 'Done', symbol: '●'},
  {id: 'blocked', label: 'Blocked', symbol: '■'},
  {id: 'skipped', label: 'Skipped', symbol: '–'},
];
const VALID_STATES = new Set(PROGRESS_STATES.map((s) => s.id));

export function emptyDoc() {
  return {metadata: {version: FORMAT_VERSION, exportedAt: null, scope: 'all-tracks'}, progress: {}};
}

/**
 * Validate and normalise an imported or stored document.
 * Returns {doc, errors}. Unknown module ids are kept only if knownIds is not given.
 */
export function normaliseDoc(raw, knownIds) {
  const errors = [];
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {doc: null, errors: ['The file is not a JSON object.']};
  if (!raw.metadata || typeof raw.metadata !== 'object') errors.push('Missing "metadata" object.');
  else if (raw.metadata.version !== FORMAT_VERSION) errors.push(`Unsupported version ${raw.metadata.version}; expected ${FORMAT_VERSION}.`);
  if (!raw.progress || typeof raw.progress !== 'object' || Array.isArray(raw.progress)) errors.push('Missing "progress" object.');
  if (errors.length) return {doc: null, errors};
  const doc = emptyDoc();
  doc.metadata.scope = typeof raw.metadata.scope === 'string' ? raw.metadata.scope.slice(0, 100) : 'all-tracks';
  doc.metadata.exportedAt = typeof raw.metadata.exportedAt === 'string' ? raw.metadata.exportedAt : null;
  let skipped = 0;
  for (const [id, entry] of Object.entries(raw.progress)) {
    if (!/^T\d-\d\d$/.test(id) || (knownIds && !knownIds.has(id))) {
      skipped += 1;
      continue;
    }
    if (!entry || typeof entry !== 'object') {
      skipped += 1;
      continue;
    }
    const status = VALID_STATES.has(entry.status) ? entry.status : 'not-started';
    const notes = typeof entry.notes === 'string' ? entry.notes.slice(0, NOTES_MAX) : '';
    const updatedAt = typeof entry.updatedAt === 'string' && !Number.isNaN(Date.parse(entry.updatedAt)) ? entry.updatedAt : null;
    doc.progress[id] = {status, notes, updatedAt};
  }
  if (skipped) errors.push(`${skipped} entr${skipped === 1 ? 'y was' : 'ies were'} ignored (unknown module id or bad shape).`);
  return {doc, errors};
}

// When browser storage is blocked or full, progress is kept here instead. Docusaurus navigates client-side, so this copy
// survives moving between the tracker and the report until the tab is closed or reloaded.
let memoryDoc = null;
let storageOk = true;
const storageListeners = new Set();

function setStorageOk(ok) {
  if (ok === storageOk) return;
  storageOk = ok;
  storageListeners.forEach((fn) => fn(ok));
}

function load() {
  if (typeof window === 'undefined') return emptyDoc();
  if (memoryDoc) return memoryDoc;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return emptyDoc();
    const {doc} = normaliseDoc(JSON.parse(raw));
    return doc || emptyDoc();
  } catch {
    setStorageOk(false);
    return emptyDoc();
  }
}

function save(doc) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(doc));
    memoryDoc = null;
    setStorageOk(true);
  } catch {
    memoryDoc = doc;
    setStorageOk(false);
  }
}

/** React hook: progress document plus update helpers. `ready` is false until the browser store is read. */
export function useProgress() {
  const [doc, setDoc] = useState(emptyDoc);
  const [ready, setReady] = useState(false);
  const [storageAvailable, setStorageAvailable] = useState(true);

  useEffect(() => {
    storageListeners.add(setStorageAvailable);
    setDoc(load());
    setStorageAvailable(storageOk);
    setReady(true);
    const onStorage = (e) => {
      if (e.key === STORAGE_KEY) setDoc(load());
    };
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener('storage', onStorage);
      storageListeners.delete(setStorageAvailable);
    };
  }, []);

  const commit = useCallback((next) => {
    setDoc(next);
    save(next);
  }, []);

  const update = useCallback(
    (id, patch) => {
      setDoc((prev) => {
        const current = prev.progress[id] || {status: 'not-started', notes: '', updatedAt: null};
        const entry = {...current, ...patch, updatedAt: new Date().toISOString()};
        if (typeof entry.notes === 'string') entry.notes = entry.notes.slice(0, NOTES_MAX);
        const next = {...prev, progress: {...prev.progress, [id]: entry}};
        save(next);
        return next;
      });
    },
    [],
  );

  return {doc, ready, storageAvailable, update, replace: commit};
}

export function statusOf(doc, id) {
  return doc.progress[id]?.status || 'not-started';
}

export function exportDoc(doc, scope = 'all-tracks') {
  const out = {
    metadata: {version: FORMAT_VERSION, exportedAt: new Date().toISOString(), scope},
    progress: doc.progress,
  };
  const blob = new Blob([JSON.stringify(out, null, 2)], {type: 'application/json'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `agentic-ai-immersion-progress-${out.metadata.exportedAt.slice(0, 10)}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return out;
}

/** Roadmap items from notes: lines that start with "First:", "Then:" or "Next:" (optional "owner: name" or "@name"). */
export function roadmapFromNotes(doc) {
  const phases = {first: [], then: [], next: []};
  for (const [id, entry] of Object.entries(doc.progress)) {
    for (const line of (entry.notes || '').split(/\r?\n/)) {
      const m = /^\s*(first|then|next)\s*[:\-]\s*(.+)$/i.exec(line);
      if (!m) continue;
      let text = m[2].trim();
      let owner = '';
      const own = /(?:\s+[—-]\s*|\s+)(?:owner:\s*|@)([^,;]+)$/i.exec(text);
      if (own) {
        owner = own[1].trim();
        text = text.slice(0, own.index).trim();
      }
      phases[m[1].toLowerCase()].push({moduleId: id, text, owner});
    }
  }
  return phases;
}
