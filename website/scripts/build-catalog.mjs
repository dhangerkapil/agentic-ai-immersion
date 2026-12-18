#!/usr/bin/env node
// Validate the workshop data and emit static/data/catalog.json.
// Fails (exit 1) on any error, so CI and `npm run build` stop on bad data.
//
// Checks:
//  1. tracks.json and every data/modules/<ID>.json match their JSON schema.
//  2. File name equals the module id; ids are unique; track, block and dependencies exist.
//  3. docPath matches the track slug and id; the module page exists at
//     docs/workshop-guide/<NN-track>/<ID>.md and its front matter slug and id match.
//  4. Every notebook/folder path exists when availability is "available".
//  5. Every track has a folder with _category_.json and index.md; no orphan module pages.
//  6. Block times in tracks.json equal the sum of their modules (warning, so content tasks can adjust times).
//  7. The delivery guide only marks planned modules with a dagger.
import fs from 'node:fs';
import path from 'node:path';
import Ajv from 'ajv';
import {
  DATA_DIR, GUIDE_DIR, REPO_DIR, SITE_DIR, docPathFor, loadModules, loadTracks, modulePagePath, readFrontMatter, readJson,
} from './lib/data.mjs';

const errors = [];
const warnings = [];
const err = (m) => errors.push(m);
const warn = (m) => warnings.push(m);

const ajv = new Ajv({allErrors: true, strict: false});
const validateTracks = ajv.compile(readJson(path.join(DATA_DIR, 'schemas', 'track.schema.json')));
const validateModule = ajv.compile(readJson(path.join(DATA_DIR, 'schemas', 'module.schema.json')));
const fmtAjv = (es) => (es || []).map((e) => `${e.instancePath || '/'} ${e.message}`).join('; ');

const tracksDoc = loadTracks();
if (!validateTracks(tracksDoc)) err(`tracks.json: ${fmtAjv(validateTracks.errors)}`);
const tracks = [...(tracksDoc.tracks || [])].sort((a, b) => a.order - b.order);
const trackById = new Map(tracks.map((t) => [t.id, t]));
if (trackById.size !== tracks.length) err('tracks.json: duplicate track id');

const modules = [];
const ids = new Set();
for (const {file, data: m} of loadModules()) {
  const where = `data/modules/${file}`;
  if (!validateModule(m)) {
    err(`${where}: ${fmtAjv(validateModule.errors)}`);
    continue;
  }
  if (file !== `${m.id}.json`) err(`${where}: file name must be ${m.id}.json`);
  if (ids.has(m.id)) err(`${where}: duplicate id ${m.id}`);
  ids.add(m.id);
  if (!m.id.startsWith(`${m.track}-`)) err(`${where}: id ${m.id} is not in track ${m.track}`);
  const track = trackById.get(m.track);
  if (!track) {
    err(`${where}: unknown track ${m.track}`);
    continue;
  }
  if (!track.blocks.some((b) => b.id === m.block)) err(`${where}: block ${m.block} is not defined for ${m.track} in tracks.json`);
  const expectedDoc = docPathFor(track, m.id);
  if (m.docPath !== expectedDoc) err(`${where}: docPath must be ${expectedDoc}`);
  const page = modulePagePath(track, m.id);
  const relPage = path.relative(SITE_DIR, page).replaceAll('\\', '/');
  if (!fs.existsSync(page)) {
    err(`${where}: module page ${relPage} is missing (run: npm run new-module -- --stubs)`);
  } else {
    const fm = readFrontMatter(page);
    if (fm.id !== m.id) err(`${relPage}: front matter id must be ${m.id}`);
    const expectedSlug = expectedDoc.replace(/^\/docs/, '');
    if (fm.slug !== expectedSlug) err(`${relPage}: front matter slug must be ${expectedSlug}`);
  }
  for (const nb of m.notebooks) {
    const exists = fs.existsSync(path.join(REPO_DIR, nb));
    if (m.availability === 'available' && !exists) err(`${where}: path ${nb} does not exist (module is available)`);
    if (m.availability === 'planned' && exists) warn(`${where}: ${nb} exists; flip availability to "available" when the module is ready`);
  }
  if (m.availability === 'available' && m.notebooks.length === 0 && m.tier !== 'demo') {
    warn(`${where}: available module lists no notebooks or folders`);
  }
  if (m.lastValidated && Number.isNaN(Date.parse(m.lastValidated))) err(`${where}: lastValidated is not a real date`);
  modules.push(m);
}
for (const m of modules) {
  for (const d of m.dependencies) {
    if (!ids.has(d)) err(`data/modules/${m.id}.json: dependency ${d} does not exist`);
    if (d === m.id) err(`data/modules/${m.id}.json: depends on itself`);
  }
}

// Reduce module links to IDs so the same check handles both "† [T1-02](...)" and "T1-02 †".
const guide = fs.readFileSync(path.join(GUIDE_DIR, 'delivery-guide.mdx'), 'utf8')
  .replace(/\[(T\d-\d\d)\]\([^)]+\)/g, '$1');
for (const m of modules) {
  if (m.availability === 'available' && new RegExp(`†\\s*${m.id}\\b|\\b${m.id}\\s*†`).test(guide)) {
    err(`delivery-guide.mdx: ${m.id} is marked planned (†) but is available`);
  }
}

// Track folders and orphan pages.
for (const t of tracks) {
  const dir = path.join(GUIDE_DIR, t.folder);
  if (!fs.existsSync(path.join(dir, '_category_.json'))) err(`docs/workshop-guide/${t.folder}/_category_.json is missing`);
  if (!fs.existsSync(path.join(dir, 'index.md'))) err(`docs/workshop-guide/${t.folder}/index.md is missing`);
  if (fs.existsSync(dir)) {
    for (const f of fs.readdirSync(dir)) {
      const mm = /^(T\d-\d\d)\.mdx?$/.exec(f);
      if (mm && !ids.has(mm[1])) err(`docs/workshop-guide/${t.folder}/${f} has no data/modules/${mm[1]}.json`);
    }
  }
  for (const b of t.blocks) {
    const sum = modules.filter((m) => m.block === b.id).reduce((s, m) => s + m.timeMinutes, 0);
    if (sum !== b.timeMinutes) warn(`tracks.json: block ${b.id} timeMinutes ${b.timeMinutes} != sum of its modules ${sum}`);
  }
}

if (warnings.length) {
  console.warn(`build-catalog: ${warnings.length} warning(s)`);
  for (const w of warnings) console.warn(`  warn  ${w}`);
}
if (errors.length) {
  console.error(`build-catalog: ${errors.length} error(s)`);
  for (const e of errors) console.error(`  error ${e}`);
  process.exit(1);
}

// Emit the catalog with derived stats (the hub, tracker and report read it).
const order = (m) => [m.track, m.id].join('|');
modules.sort((a, b) => order(a).localeCompare(order(b)));
const countBy = (list, key) => list.reduce((acc, m) => ({...acc, [m[key]]: (acc[m[key]] || 0) + 1}), {});
const catalogTracks = tracks.map((t) => {
  const ms = modules.filter((m) => m.track === t.id);
  return {
    ...t,
    docPath: `/docs/workshop-guide/${t.slug}`,
    moduleCount: ms.length,
    availableCount: ms.filter((m) => m.availability === 'available').length,
    timeMinutes: ms.reduce((s, m) => s + m.timeMinutes, 0),
    coreTimeMinutes: ms.filter((m) => m.tier === 'core').reduce((s, m) => s + m.timeMinutes, 0),
    tiers: {core: 0, elective: 0, demo: 0, ...countBy(ms, 'tier')},
    moduleIds: ms.map((m) => m.id),
  };
});
const catalog = {
  version: 1,
  generatedAt: new Date().toISOString(),
  totals: {
    modules: modules.length,
    available: modules.filter((m) => m.availability === 'available').length,
    tiers: {core: 0, elective: 0, demo: 0, ...countBy(modules, 'tier')},
    status: {ga: 0, preview: 0, mixed: 0, ...countBy(modules, 'status')},
    timeMinutes: modules.reduce((s, m) => s + m.timeMinutes, 0),
  },
  tracks: catalogTracks,
  modules,
};
const out = path.join(SITE_DIR, 'static', 'data', 'catalog.json');
fs.mkdirSync(path.dirname(out), {recursive: true});
fs.writeFileSync(out, JSON.stringify(catalog, null, 2) + '\n', 'utf8');
console.log(
  `build-catalog: OK. ${tracks.length} tracks, ${modules.length} modules ` +
    `(${catalog.totals.tiers.core} core, ${catalog.totals.tiers.elective} elective, ${catalog.totals.tiers.demo} demo; ` +
    `${catalog.totals.available} available) -> static/data/catalog.json`,
);
