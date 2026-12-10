# OllaBridge Cloud integration

SentioPilot uses the documented OllaBridge Cloud gateway, not Ollama's separate cloud service.

- Default base URL: https://ruslanmv-ollabridge.hf.space/ollama/v1
- Chat: POST /ollama/v1/chat/completions
- Model discovery: GET /ollama/v1/models
- Optional embeddings: POST /ollama/api/embeddings (model and prompt)

See https://ruslanmv-ollabridge.hf.space/docs-page and https://ollabridge.com/ for details.

Set OLLABRIDGE_BASE_URL, OLLABRIDGE_MODEL (default qwen2.5:1.5b) and, when needed, OLLABRIDGE_API_KEY. Choose a stronger available model on your paired relay for higher-quality synthesis. Cloud embeddings require OLLABRIDGE_EMBEDDING_MODEL; the model must actually be available on the relay. The lexical and local semantic backends require no cloud embedding calls.

The research command uses the model once per cluster, passing up to six selected excerpts with run-local aliases. Obvious handles, URLs, emails and long telephone-like strings are redacted; this does not guarantee anonymization. Cloud calls require explicit consent and applicable platform permission. Do not send sensitive material to a third party without review.

The response is validated for schema and existing evidence IDs; semantic grounding is not guaranteed. Invalid or unavailable model output is visibly replaced by a descriptive baseline. Embedding failures are surfaced, not silently switched to another algorithm.

The default endpoint and model follow published documentation; actual availability depends on the gateway, credentials and relay. No live model response has been verified as part of the automated tests.
