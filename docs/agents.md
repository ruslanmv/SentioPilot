# Specialist report agents

The agent layer extends a completed research run (research.json) or the bundled curated case report. It never replaces the source report. Each independently prompted specialist receives a bounded, topic-relevant and group-diverse selection of evidence, including potential counterviews. The editor synthesizes the chapters against evidence from the original pool, not model assertions alone.

## CLI

```bash
sentiopilot extend --case employment --output results/case-extended
sentiopilot extend --results results/first-video --profile employment --ai --allow-model-processing --youtube-policy-reviewed
sentiopilot extend --results results/first-video --agents psychology,ownership --ai --allow-model-processing --youtube-policy-reviewed
```

The first command produces offline evidence-review worksheets. AI mode uses the configured OllaBridge Cloud model and existing pairing token. With API-derived data, obtain applicable permission before running. For the curated case, paraphrases are the evidence, not original quotes. AI is optional and its output is exploratory.

## Custom specialists

Copy src/sentiopilot/profiles/agents_employment.json to a local JSON file. Add an agent with id, role, title, focus and keywords. Use unique lowercase identifiers, at most 24 agents, and version 1. Run with --config path/to/agents.json. Select a subset with --agents id1,id2. By default unchanged successful chapters are reused when source, agent configuration and model match; --fresh discards prior chapters. Failed chapters can be retried. The editor runs again to incorporate changes. Existing chapters from other configurations are retained when the source matches.

## Validation and privacy

Each substantive paragraph and action must cite supplied evidence aliases. Aliases are mapped back to local source IDs; invalid or unknown references cause a visible fallback. Citation validity is not semantic verification. The system does not fetch literature or validate causal claims. It does not infer identities or diagnoses. Only selected redacted excerpts are sent after explicit consent; redaction is incomplete. Keep extended_report.json and extended_report.md private; remove identifying IDs before publishing. API-derived data is subject to retention and applicable policy checks.

The output includes per-agent model/status, selected evidence IDs, paragraphs, recommendations, limitations, and an editorial synthesis. The dashboard renders chapters and their evidence, and supports adding specialists without rebuilding the underlying clusters.

The curated employment case contains 18 selected accounts plus eight supplemental paraphrased observations about audience response, geography, trust and other topics. The latter are not independent counted participants. The bundled manual example is distinct from agent output. The dashboard displays it before a generated extension is saved.
