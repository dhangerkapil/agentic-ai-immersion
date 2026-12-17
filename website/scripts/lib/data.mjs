// Shared helpers for the site data scripts (build-catalog, new-module).
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const SITE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const REPO_DIR = path.resolve(SITE_DIR, '..');
export const DATA_DIR = path.join(SITE_DIR, 'data');
export const MODULES_DIR = path.join(DATA_DIR, 'modules');
export const GUIDE_DIR = path.join(SITE_DIR, 'docs', 'workshop-guide');

export function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

export function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), {recursive: true});
  fs.writeFileSync(file, JSON.stringify(value, null, 2) + '\n', 'utf8');
}

export function loadTracks() {
  return readJson(path.join(DATA_DIR, 'tracks.json'));
}

export function loadModules() {
  return fs
    .readdirSync(MODULES_DIR)
    .filter((f) => f.endsWith('.json'))
    .sort()
    .map((f) => ({file: f, data: readJson(path.join(MODULES_DIR, f))}));
}

/** Page path for a module: docs/workshop-guide/<NN-track>/<ID>.md */
export function modulePagePath(track, id) {
  return path.join(GUIDE_DIR, track.folder, `${id}.md`);
}

export function docPathFor(track, id) {
  return `/docs/workshop-guide/${track.slug}/${id.toLowerCase()}`;
}

/** Minimal front matter reader (key: value lines between --- fences). */
export function readFrontMatter(file) {
  const text = fs.readFileSync(file, 'utf8');
  const m = /^---\r?\n([\s\S]*?)\r?\n---/.exec(text);
  const out = {};
  if (!m) return out;
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z_][\w-]*):\s*(.*)$/.exec(line);
    if (kv) out[kv[1]] = kv[2].replace(/^['"]|['"]$/g, '');
  }
  return out;
}

export const TIER_LABEL = {core: 'Core', elective: 'Elective', demo: 'Demo'};
export const STATUS_LABEL = {ga: 'GA', preview: 'Preview', mixed: 'GA + Preview'};
