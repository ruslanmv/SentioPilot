# Deploy SentioPilot to Hugging Face

## Existing private SentioPilot Space

**[Open SentioPilot](https://huggingface.co/spaces/ruslanmv/SentioPilot)**

If you already added the GitHub Actions secret `HF_TOKEN` with write access to this Space, no further deployment configuration is needed.

1. Merge changes into `main` to deploy automatically, or open [Deploy SentioPilot to Hugging Face](https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf.yml) and select **Run workflow** on main.
2. Open the Space's **App** tab once its Docker build finishes.

GitHub uploads the complete application to the existing private Space. The upload is verified at the returned commit. Hugging Face builds and starts the Docker image itself on port 7860. Docker and application tests remain in the separate [CI workflow](https://github.com/ruslanmv/SentioPilot/actions/workflows/ci.yml); deployment does not repeat those tests or poll the remote build.

If `HF_TOKEN` has not been configured, add it as a [repository Actions secret](https://github.com/ruslanmv/SentioPilot/settings/secrets/actions/new) using a [Hugging Face token](https://huggingface.co/settings/tokens) with write access to the existing Space. Never commit or share the token. No second Space or token is needed.

## Use the app

The private Space opens the synthetic demo without any research credentials by default. To enable live YouTube research, optionally configure the following in the Space's **Settings → Variables and secrets**. These are runtime settings, not deployment requirements.

| Kind | Name | Value |
|---|---|---|
| Variable | SENTIO_HF_MODE | private |
| Secret | SENTIO_ACCESS_KEY | A strong random key (at least 24 characters) |
| Secret | YOUTUBE_API_KEY | Your restricted YouTube Data API v3 key |
| Secret | OLLABRIDGE_API_KEY | Valid OllaBridge API/device token (optional if pairing in the app) |
| Variable | OLLABRIDGE_MODEL | Authorized model ID |
| Secret/variable | OLLABRIDGE_EMBEDDING_MODEL | Optional authorized embedding model ID |

Generate an access key locally with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Enter it on the Space login page; do not put it in the repository. Open the Space App tab, unlock the private workspace, complete the permissions in Settings and analyze a URL. OllaBridge device pairing and model discovery are also supported in private mode. Credentials remain server-side or in browser memory, never in the frontend build.

## Manual deployment (optional)

From a GitHub checkout, only if you prefer to publish from your own computer:

```bash
python -m pip install -U huggingface_hub
hf auth login
python hf/deploy.py --space ruslanmv/SentioPilot --existing-only
```

The staging script uploads the complete Space root, not just the `hf/` folder. No local Docker build is required to deploy.

## Click-to-use public demo (optional)

A separate [public demo Space](https://huggingface.co/spaces/ruslanmv/SentioPilot-Demo) can be configured independently using the [public demo workflow](https://github.com/ruslanmv/SentioPilot/actions/workflows/deploy-hf-demo.yml) and its own `HF_DEMO_TOKEN`. This is not required for the existing private Space. Public images are locked to the synthetic-only demo.

## Data handling

Keep live research in the private Space. The current server is a single shared workspace for trusted collaborators, not multi-tenant SaaS. Private research APIs require an access key. Storage is ephemeral by default; review retention and deletion obligations before using live data. My Channel OAuth remains local-only. See [privacy and governance](../docs/privacy.md) in the GitHub repository.

For remote build errors, inspect the Space's build and container logs. A verified upload does not prove that the remote app has started.

[Docker Spaces documentation](https://huggingface.co/docs/hub/spaces-sdks-docker)
