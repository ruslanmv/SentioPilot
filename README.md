# SentioPilot

**From human voices to scientific insights.**

SentioPilot is an open-source research studio for discovering themes in digital conversations, exploring supporting evidence, and producing transparent, reproducible research reports.

[![CI](https://github.com/ruslanmv/SentioPilot/actions/workflows/ci.yml/badge.svg)](https://github.com/ruslanmv/SentioPilot/actions/workflows/ci.yml)
[![Distribution](https://github.com/ruslanmv/SentioPilot/actions/workflows/distribution.yml/badge.svg)](https://github.com/ruslanmv/SentioPilot/actions/workflows/distribution.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

[Hugging Face demo deployment](hf/DEPLOYMENT.md#click-to-use-public-demo-recommended-for-visitors) · [Download releases](https://github.com/ruslanmv/SentioPilot/releases) · [Quick start](#quick-start) · [Documentation](#documentation) · [Report an issue](https://github.com/ruslanmv/SentioPilot/issues)

## A simpler research studio

The redesigned studio keeps **New research**, **History**, and optional **My Channel** in one workspace. Start with a video link or the no-credentials demo; required settings appear only when needed. After analysis, open **Ask report** to explore existing themes, recommendations and matching evidence locally. The assistant uses keyword retrieval and existing report content, not generated AI answers.

### Desktop studio

![SentioPilot running in Chromium: new research screen, video input, offline demo and optional My Channel](docs/images/studio-desktop.png)

### Research report and evidence assistant

![Real synthetic demo report with research metrics, selected evidence and the local question panel](docs/images/report-desktop.png)

### Mobile experience

<p align="center">
  <img src="docs/images/studio-mobile.png" alt="SentioPilot mobile home with bottom navigation" width="300">
  <img src="docs/images/chat-mobile.png" alt="SentioPilot full-screen mobile evidence assistant" width="288">
</p>

*Actual Chromium captures from the [passing browser tests](https://github.com/ruslanmv/SentioPilot/actions/runs/49732488193), using the synthetic demo where applicable. Long captures are cropped for readability; no simulated UI or live user data.*

## What you can do

- Collect accessible comments and replies from a YouTube video, subject to applicable permissions.
- Discover recurring themes through local clustering and optional multilingual embeddings.
- Explore representative and overlooked testimonies, similar comments, and evidence references.
- Generate descriptive reports without a cloud account, or opt in to OllaBridge-powered specialist analysis.
- Reopen previous research, examine the methodology, and export reports in Markdown or private JSON.
- Optionally connect **My Channel** to view authorized channel metrics, browse uploads, and analyze a selected video's comments using read-only Google OAuth.

Built for researchers, journalists, analysts, and developers working with qualitative digital conversation data. Findings are exploratory, not representative population estimates or verified factual claims.

## Quick start

### Open your private Hugging Face workspace

[Open SentioPilot on Hugging Face](https://huggingface.co/spaces/ruslanmv/SentioPilot) (owner and authorized collaborators). If the Space is still showing its Docker starter page, follow the [existing private Space deployment instructions](hf/DEPLOYMENT.md#deploy-to-the-existing-private-sentiopilot-space). The app becomes usable after the Docker source is uploaded and the remote build starts successfully.

### Try in your browser — no installation

[![Hugging Face Spaces](https://img.shields.io/badge/Hugging%20Face-Open%20demo-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/spaces/ruslanmv/SentioPilot-Demo)

The public demo link is available once the Space has been published and its build is running. It uses synthetic conversations and requires no API key or AI account. For deployment status and one-time setup, see [Hugging Face deployment](hf/DEPLOYMENT.md#click-to-use-public-demo-recommended-for-visitors).


**New to SentioPilot?** Install it using one of the options below, launch the studio, then click **Try the offline demo**. You do not need a YouTube key or an AI account to explore the synthetic example.

### Option A — Install a packaged release (recommended)

Requires **Python 3.11 or newer**. Works with a local browser on Windows, macOS, and Linux. No Node.js, Docker, or Streamlit is required for a packaged release.

Download the `sentiopilot-<version>-py3-none-any.whl` file from [GitHub Releases](https://github.com/ruslanmv/SentioPilot/releases), then run:

```bash
python -m pip install /path/to/sentiopilot-0.5.0-py3-none-any.whl
sentiopilot
```

Replace the example path and version with the downloaded wheel. Prefer a virtual environment or `pipx install /path/to/downloaded.whl` for an isolated installation. If the command is not on your PATH, use `python -m sentiopilot.cli`.

The browser opens at **http://127.0.0.1:8765**. Select **Try the offline demo** to explore a synthetic example.

Packaged wheels are built and smoke-tested by the Distribution workflow; a tagged release must be published before the wheel appears on the Releases page. If no wheel is available yet, use Option B.

### Option B — Run from source

Requires Python 3.11+ and Node.js 22+ with npm. Git is needed to clone the repository.

```bash
git clone https://github.com/ruslanmv/SentioPilot.git
cd SentioPilot
python scripts/install.py
```

The installer builds React, creates an isolated `.venv`, installs the Python application, and opens the studio. On Windows, use `py -3.11 scripts/install.py` if `python` is unavailable. For installation without launching, add `--no-launch`.

### Option C — Deploy a hosted demo or private workspace

See [Hugging Face Docker Space deployment](hf/DEPLOYMENT.md). Public mode serves only synthetic examples; real research requires an appropriately secured private workspace and authorized credentials. The current server is single-user locally or a single shared private workspace, not multi-tenant SaaS.

## Your first research project

| Mode | Required setup | Output |
| --- | --- | --- |
| Synthetic demo | None | Example clusters and evidence-review worksheets |
| Live descriptive research | Restricted YouTube API key and applicable permissions | Local themes, evidence and descriptive reports |
| AI-assisted research | Live research setup, authorized OllaBridge connection and permission to process evidence | Optional AI insights and specialist chapters |
| Imported dataset | Authorized JSONL file (CLI) | Local research without collecting YouTube data |

1. Open the studio and try the offline demo first.
2. For live research, open **Settings**, enter a restricted YouTube Data API v3 key, and confirm the applicable policies and any required approvals.
3. Paste a video URL and select **Analyze**. Descriptive analysis is the default.
4. Optionally enable AI in Settings, pair [OllaBridge Cloud](https://app.ollabridge.com), select an authorized model, and confirm permission to send evidence.
5. Explore the overview, conversation atlas, specialist chapters, evidence library and methods. Download the report when ready.

YouTube API data is subject to platform rules; the settings checkbox is an operator attestation, not approval. Review the [YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies) and [derived metrics policy](https://developers.google.com/youtube/terms/derived-metrics-policy) before live collection or analysis.

## My Channel — optional

No Google login is required for the offline demo or public video research with a configured API key. Creators can connect their own channel in the local studio to view channel totals, recent performance and uploads, then select a video for local comment analysis. See the [one-time OAuth setup guide](docs/my-channel.md). Hosted Spaces and cross-video comment analysis are not supported by this initial integration.

## How it works

<details>
<summary>Technical workflow (for developers and researchers)</summary>


```mermaid
flowchart LR
    A[Authorized conversation data] --> B[Collection and provenance]
    B --> C[Local ranking and clustering]
    C --> D[Evidence and similarity]
    D --> E[Descriptive report]
    D --> F[Optional AI synthesis]
    E --> G[Research Studio]
    F --> G
```

The default lexical backend uses normalized TF-IDF and K-means, not semantic embeddings. Optional sentence-transformer embeddings support multilingual similarity; cloud embeddings and generated insights require explicit authorization. Evidence selection includes representative, high-significance, low-engagement firsthand and peripheral examples when available. Model failures produce labeled descriptive fallbacks rather than fabricated AI output.

</details>

## Command-line research

The browser is the recommended interface. The CLI remains available for automated and reproducible research.

```bash
sentiopilot --help
sentiopilot web --no-browser
sentiopilot web --port 8766
```

From a source checkout (synthetic data):

```bash
sentiopilot research --input examples/research_demo.jsonl --output results/demo
sentiopilot extend --results results/demo --profile general
```

Activate the source installer's `.venv` first, or invoke its Python executable with `-m sentiopilot.cli`. To research an authorized JSONL dataset, replace the example input with your file. See [research workflow](docs/research-workflow.md) for collection limits, input format, and advanced options.

Live collection is also supported by the CLI with `YOUTUBE_API_KEY` set in the environment and `--youtube-policy-reviewed` supplied. AI processing additionally requires `--ai --allow-model-processing`. Use `sentiopilot pair` and `sentiopilot models` for device pairing and authorized model discovery. Never put secrets into source files, commits or reports.

Optional multilingual similarity: install the semantic extra from a source checkout with `python -m pip install -e ".[semantic]"`; the model is downloaded on first use. Legacy Streamlit dashboards remain available with the `dashboard` extra.

## Research outputs and privacy

| Output | Purpose |
| --- | --- |
| `comments.jsonl`, `collection.json` | Private source data and collection provenance |
| `coded.jsonl`, `ranked.csv`, `summary.json` | Baseline coding, ranking and aggregates |
| `research.json`, `research_report.md` | Clusters, evidence, and research findings |
| `extended_report.json`, `extended_report.md` | Specialist chapters and editorial synthesis |

Source checkouts save studio runs under `results/web`; installed wheels use `~/.sentiopilot/results`. Override the location with `SENTIO_RESULTS`. Keep reports and source excerpts private, review/redact them before sharing, and refresh or delete API data as required. SentioPilot blocks expired marked reports but does not automatically delete files or backups. To remove generated files in a specific run, use `sentiopilot purge --directory <run-directory> --yes`.

The local studio listens only on 127.0.0.1. Do not expose it directly to the internet. Cloud AI is opt-in; redaction does not guarantee anonymity. See [privacy and governance](docs/privacy.md).

## Documentation

| Guide | Description |
| --- | --- |
| [Research studio](docs/web-studio.md) | Browser workflow and local configuration |
| [Research workflow](docs/research-workflow.md) | Collection, clustering and evidence selection |
| [Scientific methodology](docs/methodology.md) | Assumptions, methods and limitations |
| [Specialist agents](docs/agents.md) | Custom profiles and extended reports |
| [OllaBridge integration](docs/ollabridge.md) | Authorized models and device pairing |
| [Privacy and governance](docs/privacy.md) | Data handling and platform obligations |
| [Deployment](hf/DEPLOYMENT.md) | Hosted synthetic demo and private Space |
| [AI and professional displacement](case_studies/ai_tech_layoffs/README.md) | Initial research case study |

The initial case includes a [manually authored report](case_studies/ai_tech_layoffs/research-report.md) based on a purposive excerpt of 18 accounts and a [12-chapter example](case_studies/ai_tech_layoffs/extended-report-example.md). Neither is a full-corpus live model result.

## Development and distribution

The primary studio uses React, TypeScript, Vite and FastAPI, backed by Python research modules.

```bash
python -m pip install -e ".[dashboard]" httpx
python -m unittest discover -s tests -v
python scripts/install.py --no-launch
```

For frontend development, start `sentiopilot web --no-browser` and run `npm run dev` in `web/`. The Vite proxy uses local port 8765.

To build a distributable wheel with the compiled frontend:

```bash
python -m pip install build
python scripts/build_wheel.py
```

The [Distribution workflow](.github/workflows/distribution.yml) builds the wheel and verifies installation, static assets and the offline demo on Windows, macOS and Linux. A matching version tag (for example `v0.5.0`) publishes the tested wheel to GitHub Releases after smoke tests pass. PyPI publication is not configured.

Contributions and reproducible bug reports are welcome. Do not include real comment corpora, personal data or credentials in issues or pull requests.

## Research limitations and citation

SentioPilot is exploratory research software. Self-selected comments do not represent the general population; clustering, scores and AI summaries require human interpretation. Offline tests do not establish scientific validity or confirm live provider availability.

If you use SentioPilot in research, cite the software using [CITATION.cff](CITATION.cff) and record the software version, source scope, analysis settings and limitations.

Released under the [MIT License](LICENSE) for source code. Third-party comments and model weights remain subject to their own terms.
