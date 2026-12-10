"""Hugging Face Docker Space entrypoint. Fail closed for private mode."""
import os
from pathlib import Path
import uvicorn
from sentiopilot.web_api import create_app

def main():
    mode=os.getenv("SENTIO_HF_MODE","demo").lower()
    if mode not in ("demo","private"):
        raise RuntimeError("SENTIO_HF_MODE must be demo or private")
    key=os.getenv("SENTIO_ACCESS_KEY","")
    if mode=="private" and len(key)<24:
        raise RuntimeError("Set a random SENTIO_ACCESS_KEY secret (at least 24 characters)")
    # Separate demo and private paths to prevent accidental exposure after mode changes.
    root=Path(os.getenv("SENTIO_RESULTS",str(Path.home()/"results")))/mode
    app=create_app(root=root,hosted_mode=mode,access_key=key)
    uvicorn.run(app,host="0.0.0.0",port=7860,workers=1,access_log=False)

if __name__=="__main__":
    main()
