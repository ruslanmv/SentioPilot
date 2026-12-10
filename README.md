# SentioPilot

## Deploy to Hugging Face Spaces

The [hf/](hf/) folder contains the Docker Space deployment configuration, staging script and uploader. See [deployment instructions](hf/DEPLOYMENT.md). No Streamlit required. Public demo is synthetic-only; use a private Space and runtime secrets for real YouTube and OllaBridge research.

## React Research Studio (v0.4)

**The primary UI is now React + TypeScript + Vite. No Streamlit installation is required.** Paste a YouTube URL, watch actual collection and analysis milestones, then explore the evidence-linked report.

Requires Python 3.11+ and Node.js 22+.

```bash
pip install -e '.[web]'
cd web
npm install
npm run build
cd ..
sentiopilot web
```

Open http://127.0.0.1:8765. Try the offline synthetic demo without credentials, or open Settings to configure YouTube and pair OllaBridge. For development, run the API in one terminal and `npm run dev` from web/ in another, then open the Vite URL. For multilingual semantic embeddings install `pip install -e '.[web,semantic]'`.

The local API is single-user, loopback-only, and runs one analysis at a time. Reports remain in results/web; history reopens completed reports. Review platform and privacy obligations before live extraction. See [React studio guide](docs/web-studio.md). The old Streamlit commands are optional legacy tools, not dependencies of the React app.

**From human voices to scientific insights.**

An open-source research workbench for turning the comments and replies of a single YouTube video into conversation clusters, significant testimonies, similar comments, evidence-linked AI findings and actionable research reports.

AI provider: [OllaBridge Cloud](https://github.com/ruslanmv/ollabridge-cloud). The dashboard runs locally. No credentials or real comment datasets are bundled.

## Quick start — offline demo

Python 3.11+.

```bash
git clone https://github.com/ruslanmv/SentioPilot.git
cd SentioPilot
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dashboard]'
sentiopilot research --input examples/research_demo.jsonl --output results/demo
sentiopilot workbench --results results/demo
```

The example is synthetic and is not evidence about a real video. Open the local Streamlit address printed by the command.

## First research case: AI and professional displacement

Default video: https://m.youtube.com/watch?v=481aTyNjJwM

Enable YouTube Data API v3 and obtain a restricted key. Review the [YouTube Developer Policies](https://developers.google.com/youtube/terms/developer-policies) and [derived metrics policy](https://developers.google.com/youtube/terms/derived-metrics-policy). Obtain any required approval for analytics and external model processing before proceeding. The flag is an operator attestation, not an approval.

```bash
export YOUTUBE_API_KEY="your-key"
export OLLABRIDGE_MODEL="qwen2.5:1.5b"
sentiopilot research --output results/first-video --youtube-policy-reviewed --ai --allow-model-processing
sentiopilot workbench --results results/first-video
```

The command defaults to the first video; pass --url for another. All accessible comments and replies are collected unless --max-comments is set. API quotas, deletion and inaccessible replies can limit coverage. If a collection already exists, analyze with --input results/first-video/comments.jsonl instead. No live corpus is bundled.

## Architecture

```mermaid
flowchart TD
 A[Video URL or JSONL] --> B[Collector and provenance]
 B --> C[Local codebook and ranking]
 C --> D[Vectorization and clustering]
 D --> E[Evidence selection and similar comments]
 E --> F[OllaBridge Cloud insights]
 E --> G[Offline descriptive report]
 F --> H[Research dashboard and report]
 G --> H
```

### Similarity engines

- **lexical** (default): local normalized TF-IDF + K-means, fast and reproducible; not a semantic embedding model.
- **semantic**: install `pip install -e '.[dashboard,semantic]'` and pass --backend semantic for multilingual sentence-transformer embeddings. First run downloads the public model.
- **cloud**: set OLLABRIDGE_EMBEDDING_MODEL and pass --backend cloud --allow-model-processing to use the documented gateway embedding endpoint.

Use --clusters N to override automatic cluster selection. Every cluster retains representative, high-significance, low-engagement firsthand and peripheral evidence when available. Neighbor IDs use cosine similarity in original vectors, not dashboard projection coordinates.

### OllaBridge Cloud

Default base: https://app.ollabridge.com/v1

Set OLLABRIDGE_BASE_URL, OLLABRIDGE_MODEL and optional OLLABRIDGE_API_KEY. The upstream default model is qwen2.5:1.5b; choose an authorized stronger model or available alias for research. The gateway may require an API key. Stub responses are rejected. See the upstream repository for model discovery and authentication. The --ai flag generates one structured insight per cluster plus a balanced cross-cluster executive synthesis with evidence IDs. It requires --allow-model-processing. If a model is unavailable or returns invalid evidence, the report visibly falls back to descriptive analysis. No external processing happens in the default lexical offline run.

Read [provider configuration](docs/ollabridge.md) and [workflow methodology](docs/research-workflow.md).

## Dashboard

- Overview: corpus size, cluster shares and narrative directions.
- Cluster atlas: interactive similarity projection and thematic terms.
- Evidence explorer: ranked excerpts, selection reasons, neighbors and source lookup.
- Research report: findings, next actions, caveats, provenance and Markdown export.

The workbench can start a new video collection or import JSONL directly. Keep it bound to localhost; it is not a multi-user authenticated service.

## Outputs

| File | Purpose |
|---|---|
| comments.jsonl | Local source corpus |
| collection.json | Collection scope and warnings |
| coded.jsonl | Baseline evidence and score |
| ranked.csv | Research-ranked IDs |
| summary.json | Baseline aggregate counts |
| research.json | Private clusters, evidence, neighbors and AI insights |
| research_report.md | Evidence-linked research report |
| report.md | Baseline report |

The legacy collect/analyze/dashboard commands remain available. Run `sentiopilot purge --directory results/first-video --yes` to remove generated data. Keep API data and evidence private, refresh or delete within applicable retention deadlines, and review/redact reports before publishing.

## Development

```bash
pip install -e '.[dashboard]'
python -m unittest discover -s tests -v
```

See [scientific methodology](docs/methodology.md), [privacy](docs/privacy.md), [OllaBridge integration](docs/ollabridge.md), and [first case study](case_studies/ai_tech_layoffs/README.md).

Version 0.3.0 is an exploratory research implementation. Automated offline tests do not establish scientific validity or confirm live provider availability. The sample is self-selected; commentary and AI-generated insights are not verified claims or representative population estimates.

MIT license for source code only. Third-party comments and model weights remain subject to their own terms.

## Device pairing

Sign in at https://app.ollabridge.com and generate a fresh device code. Run `sentiopilot pair` and enter the code at the secure prompt; then run `sentiopilot models`. CLI tokens are stored in the user's local configuration, outside the repository. Use `sentiopilot unpair` to remove the local copy; revoke the device in the OllaBridge account separately. Never share credentials in GitHub or chat.

## First case report

Read the [evidence-linked manual case report](case_studies/ai_tech_layoffs/research-report.md), or open `sentiopilot workbench` and select **First case report**. This report is based on a purposive excerpt of 18 accounts, not the full corpus or model inference. The dashboard connection panel also supports device pairing and model discovery.

## Multi-agent extended reports

Add specialist chapters to an existing report or the first case study. The employment profile contains 12 agents (labour market, human capital, structural forces, wellbeing, life stage, corporate trust, alternatives, international context, audience, ownership, methods and meaning), plus an editorial synthesis. The general profile supports arbitrary topics. See [agent configuration and usage](docs/agents.md).

```bash
sentiopilot extend --case employment --output results/case-extended
sentiopilot extend --results results/first-video --ai --allow-model-processing --youtube-policy-reviewed
```

Open the dashboard's Extended report tab, select specialists, and generate or extend the report. Custom JSON agent configurations and partial reruns are supported. Each chapter retains evidence-linked paragraphs and actions, per-agent status and limitations. Offline mode produces worksheets, not fabricated AI findings. No external sources are collected by these agents.

The first case also includes a [manually authored 12-chapter example](case_studies/ai_tech_layoffs/extended-report-example.md), visible in the dashboard before generating an agent extension. It is not a live model output or a complete corpus analysis.
