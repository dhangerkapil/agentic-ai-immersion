# Workshop hub site

The hub site, workshop guide and progress tracker for the Agentic AI Immersion workshop. It is built with
[Docusaurus 3](https://docusaurus.io/) and published to GitHub Pages at
<https://dhangerkapil.github.io/agentic-ai-immersion/>.

## Run it locally

You need Node.js 20 or later.

```bash
cd website
npm ci            # install the exact versions in package-lock.json
npm start         # validates the data, then serves http://localhost:3000/agentic-ai-immersion/
npm run build     # validates the data, then builds to website/build (broken links fail the build)
npm run serve     # serves the production build
```

`npm start` and `npm run build` run `scripts/build-catalog.mjs` first, so bad module data stops them with a clear error.

## How the site is organised

| Path | What it is |
|---|---|
| `data/tracks.json` | The nine tracks (T0 to T8): id, name, slug, folder, summary, order and timed blocks. |
| `data/modules/<ID>.json` | One file per module, so tasks never edit the same file. Schema: `data/schemas/module.schema.json`. |
| `data/schemas/` | JSON schemas for tracks and modules. |
| `scripts/build-catalog.mjs` | Validates the data and writes `static/data/catalog.json` (generated, not committed). |
| `scripts/new-module.mjs` | Scaffolds a module JSON file and its page from the template in `scripts/lib/template.mjs`. |
| `src/pages/index.js` | Hub landing page. |
| `src/pages/workshop.js` | Workshop tracker (browser-only). |
| `src/pages/report.js` | Progress report and use-case roadmap. |
| `src/pages/plan.js` | Plan: Prepare → Run → Build your roadmap. |
| `docs/workshop-guide/` | Guide home, delivery pages and one folder per track with one page per module. |
| `docs/faq/` | General and instructor FAQs. |
| `static/img/diagrams/` | Diagrams. Keep each editable `.drawio` file next to its `.svg` and `.png` exports. |

## Add or update a module

1. Scaffold it (creates `data/modules/T2-13.json` with `availability: "planned"` and the page stub):

   ```bash
   node scripts/new-module.mjs --id T2-13 --title "My module" --tier core --status preview \
     --level 300 --time 30 --notebook knowledge-and-data/8-my-module.ipynb --scenario "Contoso Bank ..."
   ```

2. Add the module's time to its block in `data/tracks.json`, or `build-catalog` prints a warning.
3. Write the page at `docs/workshop-guide/<NN-track>/<ID>.md`. Keep the front matter `id` and `slug`, and the `<ModuleHeader />` line:
   the header renders time, level, tier, status, last-validated date and requirements from the JSON file.
4. When the notebook is in the repo and validated, set `"availability": "available"` and `"lastValidated": "YYYY-MM-DD"`.
   From then on `build-catalog` fails if a listed notebook path is missing.
5. Run `npm run catalog` and `npm run build`.

`node scripts/new-module.mjs --stubs` creates any missing track folders and module pages from the data. It never overwrites a file.

### Module fields

| Field | Meaning |
|---|---|
| `id`, `title`, `track`, `block` | Stable ID `T<track>-<nn>`; the block is `<track>-core`, `<track>-elective` or `<track>-demo`. |
| `tier` | `core`, `elective` (needs an extra tenant, licence or capacity) or `demo` (instructor-led). |
| `status` | `ga`, `preview` or `mixed`. Put the detail in `statusNote`. |
| `availability` | `planned` until the content is published, then `available`. |
| `level`, `timeMinutes` | 100 to 400; estimated minutes. |
| `notebooks` | Repo-relative notebook paths (or folders for hosted agents, AgentOps and BYOUC). |
| `fsiScenario` | One sentence; fictional companies and synthetic data only. |
| `igniteIds`, `codeSources` | Public Ignite catalog IDs; code sources as `{label, url}`. |
| `requires`, `dependencies` | Readiness check IDs (`RC-*`); module IDs to do first. |
| `lastValidated`, `docPath` | `YYYY-MM-DD` or `null`; the page URL path (checked against the track slug). |

## Tracker data

The tracker keeps progress only in the browser, in `localStorage` under `aai-progress-v1`. Export and import use this shape:

```json
{
  "metadata": {"version": 1, "exportedAt": "2026-12-14T10:00:00.000Z", "scope": "all-tracks"},
  "progress": {"T1-01": {"status": "done", "notes": "First: pilot advisor agent owner: Ops lead", "updatedAt": "2026-12-14T09:59:00.000Z"}}
}
```

`status` is one of `not-started`, `in-progress`, `done`, `blocked`, `skipped`. Notes hold up to 1,000 characters. Note lines
that start with `First:`, `Then:` or `Next:` become roadmap items on the report page.

## Publishing

- `.github/workflows/website.yml` runs `npm ci`, `node scripts/build-catalog.mjs` and `npm run build` on pull requests and pushes
  that touch the site or the notebooks.
- `.github/workflows/pages.yml` deploys to GitHub Pages on push to `main` only. The repo owner enables Pages
  (Settings → Pages → Source: GitHub Actions).

## Accessibility

Keyboard navigation works everywhere (the tracker's track tabs use arrow keys, Home and End), focus is always visible, every
diagram has alt text, and text colours meet WCAG AA contrast. The palette avoids red and green, so status never depends on
those colours; each progress state also has its own symbol and border style.
