"""Upload the staged Docker Space; never upload credentials or research outputs."""
import argparse
import tempfile
from pathlib import Path
from prepare import prepare

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--space",required=True,help="username/space-name")
    p.add_argument("--public-demo",action="store_true",help="Create a public synthetic-only Space")
    args=p.parse_args()
    from huggingface_hub import HfApi
    api=HfApi()
    api.create_repo(args.space,repo_type="space",space_sdk="docker",private=not args.public_demo,exist_ok=True)
    info=api.repo_info(args.space,repo_type="space")
    if not args.public_demo and not info.private:
        raise SystemExit("Existing Space is not private. Change visibility before deploying private research.")
    with tempfile.TemporaryDirectory() as tmp:
        prepare(tmp)
        api.upload_folder(repo_id=args.space,repo_type="space",folder_path=tmp,
                          commit_message="Deploy SentioPilot React Docker Space")
    print("https://huggingface.co/spaces/"+args.space)

if __name__=="__main__":
    main()
