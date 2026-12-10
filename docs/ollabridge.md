# OllaBridge Cloud integration

SentioPilot uses the documented OllaBridge Cloud gateway, not Ollama's separate cloud service.

- Default base URL: https://app.ollabridge.com/v1
- Chat: POST /v1/chat/completions (legacy /ollama/v1 also supported)
- Model discovery: GET /v1/models
- Optional embeddings: POST /ollama/api/embeddings (model and prompt)

Authoritative upstream: https://github.com/ruslanmv/ollabridge-cloud — see README, docs/CLIENTS.md, and src/ollabridge_cloud/api/compat.py and api/ollama_proxy.py. API-key requirements depend on the deployment. Set a valid Bearer token when required. For the standalone authenticated inference gateway, configure its base URL and a supported model alias such as summary-fast; the native embeddings endpoint is specific to the cloud relay. Stub responses are explicitly rejected.

Set OLLABRIDGE_BASE_URL, OLLABRIDGE_MODEL (default qwen2.5:1.5b) and, when needed, OLLABRIDGE_API_KEY. Choose a stronger available model on your paired relay for higher-quality synthesis. Cloud embeddings require OLLABRIDGE_EMBEDDING_MODEL; the model must actually be available on the relay. The lexical and local semantic backends require no cloud embedding calls.

The research command uses the model once per cluster, passing up to six selected excerpts with run-local aliases. Obvious handles, URLs, emails and long telephone-like strings are redacted; this does not guarantee anonymization. Cloud calls require explicit consent and applicable platform permission. Do not send sensitive material to a third party without review.

The response is validated for schema and existing evidence IDs; semantic grounding is not guaranteed. Invalid or unavailable model output is visibly replaced by a descriptive baseline. Embedding failures are surfaced, not silently switched to another algorithm.

The default endpoint and model follow published documentation; actual availability depends on the gateway, credentials and relay. No live model response has been verified as part of the automated tests.

## Device pairing

The production server is https://app.ollabridge.com. POST /pair exchanges a fresh signed-in account pairing code for a device token; GET /v1/models and POST /v1/chat/completions use that token as a Bearer credential. The CLI pair command stores it locally with restrictive file permissions and binds it to the base URL. No token or pairing code appears in reports. Select a model from authorized discovery. Pairing is distinct from YouTube access and external-data processing permission. Live pairing was not verified in the authoring environment.
