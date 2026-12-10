"""Command-line entry point."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from .youtube import YouTubeClient, collect
from .pipeline import analyze
from .llm import Model
from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="sentiopilot", description="Computational social research")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("collect")
    c.add_argument("url")
    c.add_argument("--output", required=True)
    c.add_argument("--max-comments", type=int)
    c.add_argument("--no-replies", action="store_true")
    a = sub.add_parser("analyze")
    a.add_argument("--input", required=True)
    a.add_argument("--output", required=True)
    a.add_argument("--profile", choices=["general", "employment"], default="general")
    a.add_argument("--ai", action="store_true")
    a.add_argument("--allow-model-processing", action="store_true")
    a.add_argument("--youtube-policy-reviewed", action="store_true")
    d = sub.add_parser("dashboard")
    d.add_argument("--results", required=True)
    p = sub.add_parser("purge")
    p.add_argument("--directory", required=True)
    p.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "collect":
            result = collect(YouTubeClient(os.environ.get("YOUTUBE_API_KEY")), args.url, args.output,
                             args.max_comments, not args.no_replies)
            print(json.dumps(result, indent=2))
            return 0 if result["completed_requested_traversal"] or (args.max_comments and result["records"] >= args.max_comments) else 2
        if args.command == "analyze":
            if args.ai and not args.allow_model_processing:
                raise ValueError("AI mode requires --allow-model-processing after privacy review")
            result = analyze(args.input, args.output, args.profile, Model() if args.ai else None,
                             args.youtube_policy_reviewed)
            print(json.dumps({"total_comments": result["total_comments"], "topics": result["topic_counts"],
                              "model_failures": result["model_failures"], "output": args.output}, indent=2))
        if args.command == "dashboard":
            return subprocess.call([sys.executable, "-m", "streamlit", "run",
                                    str(Path(__file__).with_name("dashboard.py")), "--server.address", "127.0.0.1",
                                    "--", args.results])
        if args.command == "purge":
            if not args.yes:
                raise ValueError("Pass --yes to remove generated research files")
            for name in ("comments.jsonl", "collection.json", "coded.jsonl", "ranked.csv", "summary.json", "report.md"):
                (Path(args.directory) / name).unlink(missing_ok=True)
            print("Generated research files removed.")
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
