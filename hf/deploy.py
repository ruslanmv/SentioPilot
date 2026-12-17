"""Publish the complete Docker Space, without credentials or research outputs."""
import argparse
import tempfile
import time
from pathlib import Path
from prepare import prepare

REQUIRED_FILES = {
    "README.md", "Dockerfile", "hf_start.py", "deployment-mode.txt",
    "pyproject.toml", "src/sentiopilot/web_api.py",
    "web/package.json", "web/src/App.tsx",
}


def deploy(api, space, *, public_demo=False, existing_only=False, public_accounts=False):
    if public_accounts and (public_demo or space == "ruslanmv/SentioPilot"):
        raise ValueError("Public accounts require a separate Space; never publish the private workspace.")
    # A token scoped to an existing Space need not have repo-creation permission.
    if not existing_only:
        api.create_repo(space, repo_type="space", space_sdk="docker",
                        private=not (public_demo or public_accounts), exist_ok=True)
    info = api.repo_info(space, repo_type="space")
    if (public_demo or public_accounts) and info.private:
        raise ValueError("Refusing to overwrite a private Space with a public demo.")
    if not (public_demo or public_accounts) and (not info.private or getattr(info, "visibility", None) not in (None, "private")):
        raise ValueError("Existing Space is not private. Change visibility before deploying private research.")
    sdk = getattr(info, "sdk", None)
    if sdk and sdk != "docker":
        raise ValueError("The target Space must use the Docker SDK.")
    with tempfile.TemporaryDirectory() as tmp:
        if public_accounts:
            prepare(tmp, public_accounts=True)
        else:
            prepare(tmp, public_demo=public_demo)
        # Delegate access only for the existing verified private Space. The marker
        # contains no token; copies and ordinary Docker builds retain key auth.
        if not (public_demo or public_accounts) and space == "ruslanmv/SentioPilot":
            (Path(tmp)/"deployment-mode.txt").write_text("hf-private:ruslanmv/SentioPilot\n", encoding="utf-8")
        missing = {name for name in REQUIRED_FILES if not (Path(tmp)/name).is_file()}
        if missing:
            raise RuntimeError("Incomplete staged Space: " + ", ".join(sorted(missing)))
        commit = api.upload_folder(
            repo_id=space, repo_type="space", revision="main", folder_path=tmp,
            commit_message="Deploy SentioPilot public research beta" if public_accounts else ("Deploy SentioPilot public demo" if public_demo else "Deploy SentioPilot private Docker Space"))
    # Verify the uploaded files at the returned commit, not merely the upload response.
    remote = set(api.list_repo_files(space, repo_type="space", revision=commit.oid))
    missing = REQUIRED_FILES - remote
    if missing:
        raise RuntimeError("Remote Space is incomplete: " + ", ".join(sorted(missing)))
    print("Verified Space source commit: " + commit.oid, flush=True)
    print("https://huggingface.co/spaces/" + space, flush=True)
    return commit.oid


def wait_for_runtime(api, space, seconds):
    """Observe Hugging Face's reported stage; do not change hardware or restart."""
    start = time.monotonic()
    deadline = start + seconds
    previous = None
    while time.monotonic() < deadline:
        runtime = api.get_space_runtime(space)
        stage = str(getattr(runtime.stage, "value", runtime.stage))
        if stage != previous:
            print("Hugging Face runtime stage: " + stage, flush=True)
            previous = stage
        if stage == "RUNNING":
            print("Space reports RUNNING. Open the App tab to verify the deployed UI.", flush=True)
            return
        if stage in {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"} and time.monotonic()-start >= 30:
            raise RuntimeError("Hugging Face reports " + stage + ". Inspect the Space build/container logs.")
        time.sleep(min(10, max(0, deadline-time.monotonic())))
    raise RuntimeError("Upload verified, but Space did not report RUNNING within the timeout. Last stage: " + str(previous))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--space", required=True, help="username/space-name")
    parser.add_argument("--public-demo", action="store_true", help="Create a public synthetic-only Space")
    parser.add_argument("--public-accounts", action="store_true", help="Publish separate public OAuth research beta")
    parser.add_argument("--existing-only", action="store_true", help="Use an already created Space without attempting repository creation")
    parser.add_argument("--wait-seconds", type=int, default=0, help="Observe runtime status for up to this many seconds")
    args = parser.parse_args()
    from huggingface_hub import HfApi
    api = HfApi()
    deploy(api, args.space, public_demo=args.public_demo, existing_only=args.existing_only, public_accounts=args.public_accounts)
    if args.wait_seconds > 0:
        wait_for_runtime(api, args.space, args.wait_seconds)


if __name__ == "__main__":
    main()
