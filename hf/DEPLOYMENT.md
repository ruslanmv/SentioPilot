# Deploy SentioPilot to Hugging Face

## Existing private SentioPilot Space

**[Open SentioPilot](https://huggingface.co/spaces/ruslanmv/SentioPilot)**

If you already added the GitHub Actions secret `HF_TOKEN` with write access to this Space, no further deployment configuration is needed.

1. Merge changes into `main` to deploy automatically, or open [Deploy SentioPilot to Hugging Face](https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf.yml) and select **Run workflow** on main.
2. Open the Space's **App** tab once its Docker build finishes.

GitHub uploads the complete application to the existing private Space. The upload is verified at the returned commit. Hugging Face builds and starts the Docker image itself on port 7860. Docker and application tests remain in the separate [CI workflow](https://github.com/ruslanmv/SentioPilot/actions/workflows/ci.yml); deployment does not repeat those tests or poll the remote build.

If `HF_TOKEN` has not been configured, add it as a [repository Actions secret](https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new) using a [Hugging Face token](https://huggingface.co/settings/tokens) with write access to the existing Space. Never commit or share the token. No second Space or token is needed.

## Use the app

The existing private ruslanmv/SentioPilot Space opens the research workspace directly after Hugging Face sign-in. No SENTIO_ACCESS_KEY is required for this deployment. The upload verifies private visibility and embeds a marker tied to the reserved Space identity. **Keep the Space Private, not Protected or Public:** Hugging Face is the access boundary; changing visibility can expose data. The marker is not a live visibility monitor. Ordinary Docker builds and other Spaces retain the application access key and fail closed if it is missing. Configure research credentials below only as needed.

| Kind | Name | Value |
|---|---|---|
| Secret | SENTIO_ACCESS_KEY | Required only for other private Docker deployments (at least 24 characters) |
| Secret | YOUTUBE_API_KEY | Restricted YouTube Data API v3 key (optional server default; can be entered in Settings) |
| Secret | OLLABRIDGE_API_KEY | Valid OllaBridge API/device token (optional if pairing in the app) |
| Variable | OLLABRIDGE_MODEL | Authorized model ID |
| Secret/variable | OLLABRIDGE_EMBEDDING_MODEL | Optional authorized embedding model ID |

Open the existing private Space App tab, complete the permissions in Settings and analyze a URL. For other private deployments, generate an access key locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"` and unlock the workspace. OllaBridge device pairing and model discovery are also supported in private mode. Credentials remain server-side or in browser memory, never in the frontend build.

## Manual deployment (optional)

From a GitHub checkout, only if you prefer to publish from your own computer:

```bash
python -m pip install -U huggingface_hub
hf auth login
python hf/deploy.py --space ruslanmv/SentioPilot --existing-only
```

The staging script uploads the complete Space root, not just the `hf/` folder. No local Docker build is required to deploy. The private image is locked to production mode, even if a stale SENTIO_HF_MODE=demo variable exists.

## Separate demonstration (development only)

Local installations retain the synthetic demo for testing. The independent public demo workflow is manual-only and is not part of production deployment. Public-demo images remain locked to synthetic data; no existing remote Space is deleted.

## Data handling

Keep live research in the private Space. The current server is a single shared workspace for trusted collaborators, not multi-tenant SaaS. Private research APIs rely on Hugging Face access controls in the designated private Space or an application access key elsewhere. Keep the designated Space private throughout its lifetime; do not publish or expose its running app. Storage is ephemeral by default; review retention and deletion obligations before using live data. My Channel OAuth remains local-only. See [privacy and governance](../docs/privacy.md) in the GitHub repository.

For remote build errors, inspect the Space's build and container logs. A verified upload does not prove that the remote app has started.

[Docker Spaces documentation](https://huggingface.co/docs/hub/spaces-sdks-docker)

## Optional public account beta

Keep ruslanmv/SentioPilot private. To offer public access, run the manual **Publish public SentioPilot research beta** workflow on main. It targets the separate ruslanmv/SentioPilot-Public Space and uses the existing HF_TOKEN if that token has permission to create/write that Space. The README enables platform OAuth automatically (openid/profile only). Visitors can view the landing page without login. To start research they sign in at Hugging Face, supply their own authorized YouTube API key, and optionally pair OllaBridge. If sign-in inside an embedded Space fails due to browser cookie restrictions, open the direct Space app in a browser tab.

This beta uses temporary browser sessions, not durable account storage. Sessions expire after one hour, are lost on restart, and do not share histories or pairing tokens. Export before sign-out. Maximum 12 sessions, 5 run attempts per session, 500 comments per run, 2 simultaneous workers, and throttled pairing/model/run requests. Only lexical similarity is available. The shared private Space's keys, tokens and reports are not used in the public beta. No private visibility changes are performed. Test OAuth, pairing, limits, and platform data-processing permissions before public launch. No claim of production-grade multi-tenant persistence or security audit.
