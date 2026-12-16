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
    if args.public_demo and info.private:
        raise SystemExit("Refusing to overwrite a private Space with a public demo. Choose a separate public Space.")
    if not args.public_demo and not info.private:
        raise SystemExit("Existing Space is not private. Change visibility before deploying private research.")
    with tempfile.TemporaryDirectory() as tmp:
        prepare(tmp, public_demo=args.public_demo)
        api.upload_folder(repo_id=args.space,repo_type="space",folder_path=tmp,
                          commit_message="Deploy SentioPilot public demo" if args.public_demo else "Deploy SentioPilot private Docker Space")
    print("https://huggingface.co/spaces/"+args.space)

if __name__=="__main__":
    main()
