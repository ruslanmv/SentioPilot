# React research studio

SentioPilot uses React, TypeScript, Vite and Lucide icons with a FastAPI local bridge. There is no Streamlit runtime dependency for this UI. The Python research and agent modules remain the computational engine.

## Run

Install a packaged release wheel (see the [README](../README.md)) and run `sentiopilot`. The browser opens at http://127.0.0.1:8765. No Node.js is needed for a packaged installation. From a source checkout, run `python scripts/install.py` (Python 3.11+ and Node.js 22+ required). For development, run `sentiopilot web --no-browser` and `npm run dev` in `web/`; the Vite proxy forwards `/api` to the local backend. Use `sentiopilot web --port 8766` to select a different local port; the development proxy uses 8765.

## Flow

1. Paste a YouTube URL or choose the example URL. Settings contains credentials, permission checks, OllaBridge pairing and model discovery.
2. Start the job. The frontend polls actual pipeline progress every 750 ms: collection counts, preprocessing, clustering, evidence selection, specialist chapter completion and editorial assembly. No simulated percentages based on time; the bar represents completed stages.
3. Inspect the report: overview, themes, full specialist chapters, searchable evidence, nearest neighbours and methodology. Click evidence IDs to open supporting comments. Download Markdown and private JSON.
4. History opens completed locally stored runs. Demo uses a synthetic corpus and offline evidence-review worksheets, not real YouTube results or AI inference.

The default video selects the 12-agent employment profile; other URLs select general by default. Descriptive analysis is the default. Optional AI calls use the configured OllaBridge Cloud model only after explicit permission. Offline mode does not produce AI interpretations. Incomplete collection and fallback chapters are labeled.

## Local deployment and security

The API binds to 127.0.0.1:8765 only, rejects unexpected Host headers and cross-site browser requests, and requires a custom local request header for writes. It is not a hosted multi-tenant application; do not expose it on a public interface. The browser does not store secrets in localStorage. Pairing token remains in the existing local user configuration; YouTube keys entered in Settings are session-only. Source and report files may contain identifying information. Delete or refresh YouTube API data within applicable deadlines. The API blocks expired marked reports, but does not automatically delete files. Source checkouts save runs in `results/web`; installed wheels use `~/.sentiopilot/results` unless `SENTIO_RESULTS` is configured. Purge a run using `sentiopilot purge --directory <results-directory>/<run-id> --yes`. Jobs execute in a single local process; interruption by a server restart can leave partial files and requires a new run.

The frontend uses a reduced-motion preference, responsive layout and keyboard-focusable controls. The cluster atlas shows a maximum of 10,000 points; underlying counts and report evidence are not truncated by this visualization.

## Workspace navigation

- **Home / New research:** enter a YouTube URL, try the offline demo, or open optional My Channel in local mode. If required access is missing, a setup drawer guides the user and can immediately start analysis once requirements are met.
- **History:** reopen completed reports without restarting the analysis.
- **Report:** compact metrics, tabs for Overview, Themes, Report, Comments & evidence, and Methods; export remains available.
- **Ask report:** optional local evidence assistant. It summarizes existing cluster counts or recommendations and retrieves up to five evidence records by exact keyword overlap. It rechecks report access on each question, does not call an AI model, and does not search the full comment corpus. Evidence links jump to the selected record. Chat is held in the current report view only. It does not interpret unsupported questions or invent findings.
- **Settings:** YouTube API access, optional cloud AI, and advanced analysis parameters remain separate from the main workflow. No Google connection is required for public video research with an API key or the synthetic demo.

## Mobile layout

On narrow screens the studio uses a thumb-friendly bottom navigation bar, a stacked video input and analysis button, a full-screen report assistant, and touch-friendly settings and channel controls. The chat keeps the current report conversation when closed; selecting a citation closes the mobile chat and jumps to the evidence record. Screen safe areas and reduced-motion preferences are respected. This is a responsive browser experience, not a native Android or iOS application. A locally hosted studio remains bound to loopback; a phone needs its own supported runtime or an appropriately secured hosted deployment, not an exposed desktop server.
