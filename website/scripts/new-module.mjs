#!/usr/bin/env node
// Scaffold workshop modules from the template.
//
//   node scripts/new-module.mjs --id T2-13 --title "My module" --tier core --status preview \
//        --level 300 --time 30 --notebook knowledge-and-data/8-my-module.ipynb --scenario "Contoso Bank ..."
//       Creates data/modules/T2-13.json (availability: planned) and its page stub.
//
//   node scripts/new-module.mjs --stubs
//       Creates any missing track folders (_category_.json, index.md) and module pages for every
//       data/modules/*.json. Never overwrites an existing file.
import fs from 'node:fs';
import path from 'node:path';
import {parseArgs} from 'node:util';
import {GUIDE_DIR, MODULES_DIR, docPathFor, loadModules, loadTracks, modulePagePath, writeJson} from './lib/data.mjs';
import {renderModulePage, renderTrackCategory, renderTrackIndex} from './lib/template.mjs';

const {values: args} = parseArgs({
  options: {
    stubs: {type: 'boolean', default: false},
    id: {type: 'string'},
    title: {type: 'string'},
    tier: {type: 'string', default: 'core'},
    status: {type: 'string', default: 'preview'},
    level: {type: 'string', default: '200'},
    time: {type: 'string', default: '30'},
    notebook: {type: 'string', multiple: true, default: []},
    scenario: {type: 'string', default: 'Contoso Bank scenario (to be written)'},
    block: {type: 'string'},
  },
});

const tracks = loadTracks().tracks;
const trackById = new Map(tracks.map((t) => [t.id, t]));
const created = [];

function writeIfMissing(file, content) {
  if (fs.existsSync(file)) return false;
  fs.mkdirSync(path.dirname(file), {recursive: true});
  fs.writeFileSync(file, content, 'utf8');
  created.push(path.relative(process.cwd(), file));
  return true;
}

function ensureTrack(track) {
  const dir = path.join(GUIDE_DIR, track.folder);
  writeIfMissing(path.join(dir, '_category_.json'), JSON.stringify(renderTrackCategory(track), null, 2) + '\n');
  writeIfMissing(path.join(dir, 'index.md'), renderTrackIndex(track));
}

if (args.stubs) {
  tracks.forEach(ensureTrack);
  for (const {data: m} of loadModules()) {
    const track = trackById.get(m.track);
    if (!track) throw new Error(`${m.id}: unknown track ${m.track}`);
    writeIfMissing(modulePagePath(track, m.id), renderModulePage(m, track));
  }
} else {
  if (!args.id || !args.title) {
    console.error('Usage: new-module.mjs --id T<n>-<nn> --title "..." [--tier core|elective|demo] [--status ga|preview|mixed]\n' +
      '       [--level 100|200|300|400] [--time 30] [--notebook path]... [--scenario "..."]   or   new-module.mjs --stubs');
    process.exit(2);
  }
  if (!/^T\d-\d\d$/.test(args.id)) throw new Error('--id must look like T2-13');
  const track = trackById.get(args.id.split('-')[0]);
  if (!track) throw new Error(`No track for ${args.id}`);
  const file = path.join(MODULES_DIR, `${args.id}.json`);
  if (fs.existsSync(file)) throw new Error(`${file} already exists`);
  const block = args.block || `${track.id}-${args.tier}`;
  if (!track.blocks.some((b) => b.id === block)) {
    throw new Error(`Block ${block} is not in tracks.json for ${track.id}; add it there first (C1 owns tracks.json).`);
  }
  const mod = {
    id: args.id,
    title: args.title,
    track: track.id,
    block,
    tier: args.tier,
    status: args.status,
    availability: 'planned',
    level: Number(args.level),
    timeMinutes: Number(args.time),
    notebooks: args.notebook,
    fsiScenario: args.scenario,
    igniteIds: [],
    codeSources: [],
    requires: [],
    dependencies: ['T0-01'],
    lastValidated: null,
    docPath: docPathFor(track, args.id),
  };
  writeJson(file, mod);
  created.push(path.relative(process.cwd(), file));
  ensureTrack(track);
  writeIfMissing(modulePagePath(track, mod.id), renderModulePage(mod, track));
  console.log('Next: update the block timeMinutes in data/tracks.json, then run npm run catalog.');
}

console.log(created.length ? `Created ${created.length} file(s):\n  ${created.join('\n  ')}` : 'Nothing to create.');
