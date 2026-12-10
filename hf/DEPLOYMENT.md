# Deploy SentioPilot to Hugging Face

## Recommended: private Docker Space

1. Sign in at https://huggingface.co/new-space. Create a Space named SentioPilot, choose Docker (Blank), and select Private visibility.
2. On your computer, from the GitHub checkout, run:

```bash
pip install -U huggingface_hub
hf auth login
python hf/deploy.py --space YOUR_USERNAME/SentioPilot
```

The deploy script stages a clean standalone Space root, uploads the frontend, research engine, Dockerfile and YAML README, and refuses a public existing Space unless explicitly using --public-demo. It does not upload data, tokens, node_modules or local results. Hugging Face builds the Docker image automatically.

3. In Space Settings → Variables and secrets configure:

| Kind | Name | Value |
|---|---|---|
| Variable | SENTIO_HF_MODE | private |
| Secret | SENTIO_ACCESS_KEY | A strong random key (at least 24 characters) |
| Secret | YOUTUBE_API_KEY | Your restricted YouTube Data API v3 key |
| Secret | OLLABRIDGE_API_KEY | Valid OllaBridge API/device token (optional if pairing in the app) |
| Variable | OLLABRIDGE_MODEL | Authorized model ID |
| Secret/variable | OLLABRIDGE_EMBEDDING_MODEL | Optional authorized embedding model ID |

Generate an access key locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Enter it on the Space login page; do not put it in the repository. Open the Space App tab, unlock the private workspace, complete the permissions in Settings and analyze a URL. OllaBridge device pairing and model discovery are also supported in private mode. Credentials remain server-side or in browser memory, never in the frontend build.

## Public demo

```bash
python hf/deploy.py --space YOUR_USERNAME/SentioPilot-Demo --public-demo
```

Leave SENTIO_HF_MODE at demo and do not configure real credentials. Only the fixed synthetic dataset is available; live extraction, pairing and cloud model discovery are rejected server-side. The demo result is reused across visitors. Use a separate Space for private research. Do not set private mode in a public Space.

## Manual staging or local Docker check

```bash
python hf/prepare.py --output /tmp/sentiopilot-space
docker build -t sentiopilot-hf /tmp/sentiopilot-space
docker run --rm -p 7860:7860 sentiopilot-hf
```

Visit http://localhost:7860. To deploy manually, upload the contents of the staging directory (not the hf directory itself) to the root of your Docker Space. Hugging Face expects the root README metadata and root Dockerfile.

The default image uses the CPU lexical similarity backend and optional cloud embeddings. For local multilingual sentence transformers, change INSTALL_SEMANTIC to 1 in the Space Dockerfile or build locally with --build-arg INSTALL_SEMANTIC=1; model downloads and larger memory requirements apply.

## Data handling and operational limits

This is a single shared workspace for trusted collaborators, not multi-tenant SaaS. Use Private Space visibility and keep the access key restricted. All private API routes require that key. The public bootstrap endpoint exposes only hosting mode. The server binds to 0.0.0.0:7860 for the Hugging Face proxy. The access key is held in browser memory; reload requires unlocking again.

Storage is ephemeral by default, so results and device pairing may be lost on restart. If using a persistent storage mount, configure SENTIO_RESULTS to its path and implement retention/deletion; mode-specific directories separate demo and private data. The private workspace limits run directories to 50; one active run per process. Public demo retries are bounded. The API blocks expired YouTube API reports but does not automatically delete files. Review platform permissions and retention obligations before live research. Do not expose private reports or share credentials.

Docker Spaces documentation: https://huggingface.co/docs/hub/en/spaces-sdks-docker

## Deploy from GitHub Actions (existing ruslanmv/SentioPilot Space)

Create a fine-grained Hugging Face token with write access to this Space only at https://huggingface.co/settings/tokens. Store it as a GitHub **repository Actions secret** named `HF_TOKEN` at https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new. Never paste the token into chat, a file, or workflow inputs.

Review the manual deployment workflow at .github/workflows/deploy-hf.yml, then open https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf.yml and choose **Run workflow** on main. The runner uploads to the existing private Space. The uploader checks private visibility. It does not configure runtime credentials; add the research secrets in Hugging Face Space Settings separately. A successful upload is not proof that the Docker build or live AI inference succeeded: inspect the Space logs after uploading. Revoke the deployment token when no longer needed.
