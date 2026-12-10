"""Reproducible coding, ranking and reporting."""
import csv
import json
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
from . import __version__
from .storage import read_comments, write_json, write_jsonl, digest, now
from .analysis import profile, baseline, rank


def analyze(source, output, profile_name="general", model=None, policy_reviewed=False):
    source, output = Path(source), Path(output)
    rows = read_comments(source)
    config = profile(profile_name)
    collection = source.parent / "collection.json"
    provenance = json.loads(collection.read_text()) if collection.exists() else None
    youtube = any(r["source"] == "youtube_api" for r in rows) or (
        provenance is not None and provenance.get("source") == "youtube_api")
    if youtube:
        if not policy_reviewed:
            raise ValueError("Review YouTube policies and applicable approvals, then pass --youtube-policy-reviewed")
        for r in rows:
            if r["source"] == "youtube_api":
                stamp = r.get("collected_at")
                if not stamp or datetime.now(timezone.utc) - datetime.fromisoformat(stamp) >= timedelta(days=30):
                    raise ValueError("API data is stale or missing its timestamp; refresh or delete it")
    coded = []
    failures = 0
    for row in rows:
        if model:
            try:
                result = model.code(row["text"], config)
            except (ValueError, KeyError, TypeError, IndexError):
                failures += 1
                result = baseline(row["text"], config)
                result["method"] = "keyword_fallback"
        else:
            result = baseline(row["text"], config)
        coded.append({**row, **result})
    ranked = rank(coded)
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "coded.jsonl", [{k: v for k, v in r.items() if k != "text"} for r in ranked])
    with (output / "ranked.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "research_score", "firsthand", "topics", "likes", "method"])
        for r in ranked:
            cid = r["id"]
            if cid.startswith(("=", "+", "-", "@", "\t", "\r", "\n")):
                cid = "'" + cid
            writer.writerow([cid, r["research_score"], r["firsthand"], ";".join(r["topics"]), r["likes"], r["method"]])
    counts = Counter(t for r in ranked for t in r["topics"])
    summary = {"version": __version__, "analyzed_at": now(), "input_sha256": digest(source),
               "profile": config, "total_comments": len(ranked),
               "firsthand_candidates": sum(r["firsthand"] for r in ranked),
               "topic_counts": dict(counts.most_common()), "methods": dict(Counter(r["method"] for r in ranked)),
               "model": model.model if model else None, "model_failures": failures,
               "collection": provenance, "limitations": [
                   "Self-selected comments; not a representative population.",
                   "Firsthand labels are candidate self-reports, not verified facts.",
                   "Topic counts overlap; keyword baseline is English-oriented.",
                   "Research score is heuristic and not scientifically validated.",
                   "No causal inference or demographic inference."]}
    write_json(output / "summary.json", summary)
    lines = ["# SentioPilot research report", "", f"Profile: {profile_name}",
             f"Analyzed records: {len(ranked)}", f"Candidate firsthand accounts: {summary['firsthand_candidates']}",
             "", "## Topics", "", "| Topic | Count | Share of comments |", "|---|---:|---:|"]
    for topic, count in counts.most_common():
        lines.append(f"| {topic} | {count} | {count / max(1, len(ranked)):.1%} |")
    lines += ["", "## Method and coverage", "", f"Model fallbacks: {failures}.",
              "Collection coverage is recorded in summary.json; imported datasets may have unknown coverage.",
              "", "## Limitations", ""] + ["- " + s for s in summary["limitations"]]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary
