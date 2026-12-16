# Deploy SentioPilot to Hugging Face

## Click-to-use public demo (recommended for visitors)

Target: [ruslanmv/SentioPilot-Demo](https://huggingface.co/spaces/ruslanmv/SentioPilot-Demo). This URL becomes usable after successful publication and the Hugging Face build.

**One-time setup:**

1. Create a separate [public Docker Space](https://huggingface.co/new-space) named `SentioPilot-Demo` under `ruslanmv`. Choose Docker / Blank and an eligible CPU hardware option. Check Hugging Face plan and compute requirements; no hardware upgrade is requested by this project.
2. Create a fine-grained [Hugging Face token](https://huggingface.co/settings/tokens) with write permission to this demo Space only.
3. Store the token as the GitHub Actions repository secret [HF_DEMO_TOKEN](https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new). Do not share it in chat or commit it.
4. Open [Publish public Hugging Face demo](https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf-demo.yml) and run it on main. Once configured, changes to application or deployment files on main also trigger publication.
5. Check the Space build logs. When running, share the Space link; visitors select **Run offline demo**. No installation or research credentials are required.

The workflow builds and smoke-tests the exact public deployment before uploading. The staged Docker image includes a public-demo policy marker that overrides a mistaken private-mode variable. It does not expose real research or credentials. A deployment upload is not confirmation of successful hosted startup.

## Deploy to the existing private SentioPilot Space

If [ruslanmv/SentioPilot](https://huggingface.co/spaces/ruslanmv/SentioPilot) displays **Get started with your Docker Space**, the Space has not received the complete application. Do not copy the example Hello World app. The existing Space is the deployment target; no second Space or visibility change is necessary.

1. Add a fine-grained Hugging Face token with write access to **ruslanmv/SentioPilot** as the GitHub repository secret [HF_TOKEN](https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new). `HF_DEMO_TOKEN` is for the separate public demo, not this Space.
2. Merge the deployment changes into main. The [private deployment workflow](https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf.yml) then runs automatically; it can also be started manually on main.
3. The workflow builds and tests the actual Docker app in demo and private modes, uploads the complete Space root to the existing repository, verifies the files at the returned Hub commit and observes the reported runtime stage.
4. Open [SentioPilot](https://huggingface.co/spaces/ruslanmv/SentioPilot) and select the **App** tab. With default runtime variables, the private Space opens the credential-free synthetic demo. To enable live research, configure the separate runtime secrets below.

**Manual fallback:** Download the `SentioPilot-HuggingFace-Docker` artifact from the private deployment workflow, unzip its inner ZIP, and upload the extracted files and directories to the **root** of the existing Space. The root must contain `README.md`, `Dockerfile`, `hf_start.py`, `deployment-mode.txt`, `pyproject.toml`, `src/` and `web/`. Do not upload just the GitHub `hf/` directory or leave the bundle inside a nested folder. The artifact contains application source only, not credentials or reports.

### Private Docker Space (live research)

1. Sign in at https://huggingface.co/new-space. Create a Space named SentioPilot, choose Docker (Blank), and select Private visibility.
2. On your computer, from the GitHub checkout, run:

```bash
pip install -U huggingface_hub
hf auth login
python hf/deploy.py --space YOUR_USERNAME/SentioPilot --existing-only --wait-seconds 600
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

The `--public-demo` flag creates a synthetic-only deployment marker. Leave SENTIO_HF_MODE at demo and do not configure real credentials. It rejects an existing private Space rather than overwriting it. Only the fixed synthetic dataset is available; live extraction, pairing and cloud model discovery are rejected server-side. The demo result is reused across visitors. Use a separate Space for private research. Do not set private mode in a public Space.

## Manual staging or local Docker check

```bash
python hf/prepare.py --output /tmp/sentiopilot-space --public-demo
docker build -t sentiopilot-hf /tmp/sentiopilot-space
docker run --rm -p 7860:7860 sentiopilot-hf
```

Visit http://localhost:7860. Omit `--public-demo` when staging a separate private, configurable deployment. To deploy manually, upload the contents of the staging directory (not the hf directory itself) to the root of your Docker Space. Hugging Face expects the root README metadata and root Dockerfile.

The default image uses the CPU lexical similarity backend and optional cloud embeddings. For local multilingual sentence transformers, change INSTALL_SEMANTIC to 1 in the Space Dockerfile or build locally with --build-arg INSTALL_SEMANTIC=1; model downloads and larger memory requirements apply.

## Data handling and operational limits

This is a single shared workspace for trusted collaborators, not multi-tenant SaaS. Use Private Space visibility and keep the access key restricted. All private API routes require that key. The public bootstrap endpoint exposes only hosting mode. The server binds to 0.0.0.0:7860 for the Hugging Face proxy. The access key is held in browser memory; reload requires unlocking again.

Storage is ephemeral by default, so results and device pairing may be lost on restart. If using a persistent storage mount, configure SENTIO_RESULTS to its path and implement retention/deletion; mode-specific directories separate demo and private data. The private workspace limits run directories to 50; one active run per process. Public demo retries are bounded. The API blocks expired YouTube API reports but does not automatically delete files. Review platform permissions and retention obligations before live research. Do not expose private reports or share credentials.

Docker Spaces documentation: https://huggingface.co/docs/hub/en/spaces-sdks-docker

## Deploy from GitHub Actions (existing ruslanmv/SentioPilot Space)

Create a fine-grained Hugging Face token with write access to this Space only at https://huggingface.co/settings/tokens. Store it as a GitHub **repository Actions secret** named `HF_TOKEN` at https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new. Never paste the token into chat, a file, or workflow inputs.

The private deployment runs on relevant changes to main, or via **Run workflow**. Missing authorization is an explicit deployment failure, not a successful upload. The package artifact remains available for manual installation. The workflow never changes Space visibility or requests paid hardware. Runtime secrets remain separate; check the Space App tab and build logs even after the API reports RUNNING.
