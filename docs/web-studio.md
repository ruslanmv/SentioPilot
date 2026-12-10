# React research studio

SentioPilot v0.4 uses React, TypeScript, Vite and Lucide icons with a FastAPI local bridge. There is no Streamlit runtime dependency for this UI. The Python research and agent modules remain the computational engine.

## Run

From the repository root, install `pip install -e '.[web]'`, run `cd web && npm install && npm run build && cd ..`, then `sentiopilot web`. Open http://127.0.0.1:8765. Node 22+ is recommended. For development, use npm run dev in web/ with the API already running. The Vite proxy forwards /api to the local backend.

## Flow

1. Paste a YouTube URL or choose the example URL. Settings contains credentials, permission checks, OllaBridge pairing and model discovery.
2. Start the job. The frontend polls actual pipeline progress every 750 ms: collection counts, preprocessing, clustering, evidence selection, specialist chapter completion and editorial assembly. No simulated percentages based on time; the bar represents completed stages.
3. Inspect the report: overview, themes, full specialist chapters, searchable evidence, nearest neighbours and methodology. Click evidence IDs to open supporting comments. Download Markdown and private JSON.
4. History opens completed locally stored runs. Demo uses a synthetic corpus and offline evidence-review worksheets, not real YouTube results or AI inference.

The default video selects the 12-agent employment profile; other URLs select general by default. AI calls use the configured OllaBridge Cloud model. Offline mode does not produce AI interpretations. Incomplete collection and fallback chapters are labeled.

## Local deployment and security

The API binds to 127.0.0.1:8765 only, rejects unexpected Host headers and cross-site browser requests, and requires a custom local request header for writes. It is not a hosted multi-tenant application; do not expose it on a public interface. The browser does not store secrets in localStorage. Pairing token remains in the existing local user configuration; YouTube keys entered in Settings are session-only. Source and report files may contain identifying information. Delete or refresh YouTube API data within applicable deadlines. The API blocks expired marked reports, but does not automatically delete files. Purge a run using `sentiopilot purge --directory results/web/<run-id> --yes`. Jobs execute in a single local process; interruption by a server restart can leave partial files and requires a new run.

The frontend uses a reduced-motion preference, responsive layout and keyboard-focusable controls. The cluster atlas shows a maximum of 10,000 points; underlying counts and report evidence are not truncated by this visualization.
