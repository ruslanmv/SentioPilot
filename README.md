# SentioPilot

**From human voices to scientific insights.**

SentioPilot is an open-source, single-video computational social research toolkit. It collects accessible YouTube comments and replies, imports independent research datasets, identifies themes and firsthand accounts, ranks evidence, and exports auditable reports. AI coding is optional; the default baseline is deterministic and offline.

## Quick start

Requires Python 3.11+.

```bash
git clone https://github.com/ruslanmv/SentioPilot.git
cd SentioPilot
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
sentiopilot analyze --input examples/synthetic.jsonl --output results/demo --profile employment
sentiopilot dashboard --results results/demo
```

Install the dashboard first with `pip install -e '.[dashboard]'`.

## Research a video

Enable YouTube Data API v3 in Google Cloud, create a restricted API key, then set the environment variable YOUTUBE_API_KEY. Never commit credentials.

```bash
export YOUTUBE_API_KEY="your-key"
sentiopilot collect https://m.youtube.com/watch?v=481aTyNjJwM --output results/video
sentiopilot analyze --input results/video/comments.jsonl --output results/video --profile employment
```

Collection follows all accessible pages and replies by default. Use --max-comments 100 to limit total records or --no-replies to omit replies. Collection writes a manifest with counts and any partial-coverage warnings. Comments may be removed, disabled or inaccessible. No author names or channel IDs are collected. A comment ID is retained locally for deduplication and traceability.

**Important:** Before analysing YouTube API data, review the [Developer Policies](https://developers.google.com/youtube/terms/developer-policies) and [additional derived-metrics policy](https://developers.google.com/youtube/terms/derived-metrics-policy). If your use requires approval for derived metrics, obtain it first. The CLI requires explicit --youtube-policy-reviewed for analysis of API-collected data. Delete or refresh stored API data within the applicable retention period (normally 30 days). Do not publish raw datasets. See docs/privacy.md.

```bash
sentiopilot analyze --input results/video/comments.jsonl --output results/video --profile employment --youtube-policy-reviewed
```

## Optional AI coding

Use an OpenAI-compatible chat-completions endpoint with a model that supports JSON output. By default the AI mode is off. Only send text to a model if you have the appropriate rights and privacy safeguards; prefer a local endpoint.

```bash
export SENTIO_MODEL="your-model"
export SENTIO_BASE_URL="http://localhost:11434/v1"
sentiopilot analyze --input examples/synthetic.jsonl --output results/ai --profile employment --ai --allow-model-processing
```

For remote endpoints set SENTIO_API_KEY. AI coding uses exact source spans, rejects unsupported excerpts, and labels claims as self-reported. A valid excerpt does not itself prove a label is correct. The baseline uses English keyword heuristics, not semantic inference. Other languages require appropriate models and validation.

## Outputs

- comments.jsonl: local source dataset (collector only)
- collection.json: source and coverage manifest
- coded.jsonl: evidence spans, topics, firsthand flag, research score and method
- ranked.csv: ranked evidence without raw text
- summary.json: counts, denominators, warnings and method
- report.md: aggregate findings and limitations

Run `sentiopilot purge --directory results/video` to remove generated research data (requires --yes). Review generated outputs before sharing.

## Development

```bash
python -m unittest discover -s tests -v
```

See [methodology](docs/methodology.md), [privacy](docs/privacy.md), and [case study](case_studies/ai_tech_layoffs/README.md).

Version 0.1.0 is a functional research MVP, not a validated scientific measurement instrument. Topic modelling with embeddings, multilingual benchmarking, annotation agreement and statistical hypothesis testing are future work. No inference about an entire population should be made from one comment section.

MIT license for code only; source comments remain subject to their own rights and platform terms.
