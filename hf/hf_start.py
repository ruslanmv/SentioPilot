"""Hugging Face Docker Space entrypoint. Fail closed for private mode."""
import os
from pathlib import Path
import uvicorn
from sentiopilot.web_api import create_app

def deployment_mode(marker=None):
    marker = Path(marker) if marker is not None else Path(__file__).with_name("deployment-mode.txt")
    policy = marker.read_text(encoding="utf-8").strip()
    if policy == "public-accounts":
        return "public-accounts"
    if policy == "public-demo":
        # A stale or misconfigured Space variable must not enable private research.
        return "demo"
    if policy == "hf-private:ruslanmv/SentioPilot":
        return "private"
    if policy == "private-production":
        # A stale demo variable cannot turn a production image into a demo.
        return "private"
    if policy != "configurable":
        raise RuntimeError("Unknown deployment policy; rebuild the Space from a staged folder")
    mode = os.getenv("SENTIO_HF_MODE", "demo").lower()
    if mode not in ("demo", "private"):
        raise RuntimeError("SENTIO_HF_MODE must be demo or private")
    return mode


def use_hf_access(marker=None):
    """Use the platform's access boundary only for the intended private Space.

    SPACE_ID is a reserved platform variable. Never trust a client-supplied
    HTTP header or enable this for an arbitrary copied Docker image.
    The Space must remain Private (not Protected or Public).
    """
    marker = Path(marker) if marker is not None else Path(__file__).with_name("deployment-mode.txt")
    return (marker.read_text(encoding="utf-8").strip() == "hf-private:ruslanmv/SentioPilot"
            and os.getenv("SPACE_ID") == "ruslanmv/SentioPilot"
            and os.getenv("SPACE_HOST", "").split(",")[0].strip().lower() == "ruslanmv-sentiopilot.hf.space")


def main():
    mode = deployment_mode()
    if mode == "public-accounts":
        from sentiopilot.public_studio import create_public_app
        uvicorn.run(create_public_app(),host="0.0.0.0",port=7860,workers=1,access_log=False)
        return
    key=os.getenv("SENTIO_ACCESS_KEY","")
    hf_access = mode == "private" and use_hf_access()
    if mode=="private" and not hf_access and len(key)<24:
        print("Workspace setup required: configure SENTIO_ACCESS_KEY in Space secrets.", flush=True)
    # Separate demo and private paths to prevent accidental exposure after mode changes.
    root=Path(os.getenv("SENTIO_RESULTS",str(Path.home()/"results")))/mode
    app=create_app(root=root,hosted_mode=mode,access_key=key,
                   allow_unconfigured_private=True, trusted_private_proxy=hf_access)
    uvicorn.run(app,host="0.0.0.0",port=7860,workers=1,access_log=False)

if __name__=="__main__":
    main()
