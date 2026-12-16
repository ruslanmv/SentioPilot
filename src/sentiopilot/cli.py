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
    pair_parser = sub.add_parser("pair", help="Link this local SentioPilot installation to OllaBridge")
    pair_parser.add_argument("--server", default="https://app.ollabridge.com")
    sub.add_parser("unpair", help="Remove locally stored token")
    sub.add_parser("models", help="List authorized OllaBridge models")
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
    r = sub.add_parser("research", help="Collect or import, cluster, rank evidence and generate insights")
    r.add_argument("--url")
    r.add_argument("--input")
    r.add_argument("--output", required=True)
    r.add_argument("--profile", choices=["general", "employment"], default="employment")
    r.add_argument("--question", default=None)
    r.add_argument("--backend", choices=["lexical", "semantic", "cloud"], default="lexical")
    r.add_argument("--clusters", type=int)
    r.add_argument("--max-comments", type=int)
    r.add_argument("--ai", action="store_true", help="Generate insights through OllaBridge Cloud")
    r.add_argument("--allow-model-processing", action="store_true")
    r.add_argument("--youtube-policy-reviewed", action="store_true")
    e = sub.add_parser("extend", help="Extend a research report with specialist agent chapters")
    source = e.add_mutually_exclusive_group(required=True)
    source.add_argument("--results", help="Directory containing research.json")
    source.add_argument("--case", choices=["employment"], help="Bundled curated case")
    e.add_argument("--output")
    e.add_argument("--profile", choices=["employment","general"], default="employment")
    e.add_argument("--config")
    e.add_argument("--agents", help="Comma-separated agent IDs")
    e.add_argument("--ai", action="store_true")
    e.add_argument("--allow-model-processing", action="store_true")
    e.add_argument("--youtube-policy-reviewed", action="store_true")
    e.add_argument("--fresh", action="store_true")
    web = sub.add_parser("web", help="Open the local research studio (default command)")
    web.add_argument("--no-browser", action="store_true", help="Start the API without opening a browser")
    web.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
    w = sub.add_parser("workbench", help="Open the single-video research dashboard")
    w.add_argument("--results", default="results/first-video")
    d = sub.add_parser("dashboard")
    d.add_argument("--results", required=True)
    p = sub.add_parser("purge")
    p.add_argument("--directory", required=True)
    p.add_argument("--yes", action="store_true")
    argv = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argv or ["web"])
    try:
        if args.command == "pair":
            from getpass import getpass
            from .pairing import pair, save_token
            base, token = pair(getpass("OllaBridge pairing code: "), args.server)
            save_token(base, token)
            print("Device paired; token saved to local user configuration.")
            return 0
        if args.command == "unpair":
            from .pairing import forget_token
            forget_token()
            print("Local token removed. Revoke the device on your OllaBridge dashboard if needed.")
            return 0
        if args.command == "models":
            from .cloud import OllaBridge
            result = OllaBridge().models()
            print(json.dumps([x["id"] for x in result.get("data", [])], indent=2))
            return 0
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
        if args.command == "research":
            from .research import research, FIRST_VIDEO, FIRST_QUESTION
            if (args.ai or args.backend == "cloud") and not args.allow_model_processing:
                raise ValueError("Cloud processing requires --allow-model-processing")
            if args.input and args.url:
                raise ValueError("Choose --input or --url, not both")
            if args.input:
                source = Path(args.input)
            else:
                if not args.youtube_policy_reviewed:
                    raise ValueError("Review YouTube policies and applicable approvals, then pass --youtube-policy-reviewed")
                manifest = collect(YouTubeClient(os.environ.get("YOUTUBE_API_KEY")), args.url or FIRST_VIDEO,
                                   args.output, args.max_comments)
                if not manifest["records"]:
                    raise ValueError("No comments collected; inspect collection.json")
                source = Path(args.output) / "comments.jsonl"
            result = research(source, args.output, args.profile, args.question or FIRST_QUESTION,
                              args.backend, args.clusters, use_ai=args.ai,
                              policy_reviewed=args.youtube_policy_reviewed,
                              allow_model_processing=args.allow_model_processing)
            print(json.dumps({"comments":result["total"], "clusters":len(result["clusters"]),
                              "ai_failures":result["ai_failures"],"output":args.output}, indent=2))
        if args.command == "extend":
            from .agents import load_agents, case_source, extend_report
            if args.case and not args.output:
                raise ValueError("--case requires --output")
            data = case_source() if args.case else json.loads((Path(args.results)/"research.json").read_text(encoding="utf-8"))
            result = extend_report(data, args.output or args.results,
                agents=load_agents(args.profile,args.config), selected_ids=args.agents.split(",") if args.agents else None,
                use_ai=args.ai, allow_model_processing=args.allow_model_processing,
                policy_reviewed=args.youtube_policy_reviewed, resume=not args.fresh,
                progress=lambda agent,status: print(f"{agent}: {status}",file=sys.stderr))
            print(json.dumps({"chapters":len(result["chapters"]),"editor":result["editor"]["status"]},indent=2))
            return 0
        if args.command == "web":
            from .web_api import serve
            serve(open_browser=not args.no_browser, port=args.port)
            return 0
        if args.command == "workbench":
            return subprocess.call([sys.executable, "-m", "streamlit", "run",
                                    str(Path(__file__).with_name("workbench.py")), "--server.address", "127.0.0.1",
                                    "--", args.results])
        if args.command == "dashboard":
            return subprocess.call([sys.executable, "-m", "streamlit", "run",
                                    str(Path(__file__).with_name("dashboard.py")), "--server.address", "127.0.0.1",
                                    "--", args.results])
        if args.command == "purge":
            if not args.yes:
                raise ValueError("Pass --yes to remove generated research files")
            for name in ("comments.jsonl", "collection.json", "coded.jsonl", "ranked.csv", "summary.json", "report.md", "research.json", "research_report.md", "imported.jsonl", "extended_report.json", "extended_report.md", "studio.json"):
                (Path(args.directory) / name).unlink(missing_ok=True)
            print("Generated research files removed.")
        return 0
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
