"""Transparent baseline and auditable significance ranking."""
import math
import re
import json
from collections import Counter
from importlib.resources import files

FIRSTHAND = re.compile(r"\b(i (?:was|am|worked|lost|have|had|started|spent|experienced|got)|my (?:job|career|company|experience)|happened to me)\b", re.I)
SPECIFIC = re.compile(r"\b\d+\s*(?:years?|months?|weeks?|days?)\b|\b(?:mortgage|severance|contract|retraining|redundancy)\b", re.I)


def profile(name):
    if name not in ("general", "employment"):
        raise ValueError("Unknown research profile")
    return json.loads(files("sentiopilot").joinpath("profiles", name + ".json").read_text(encoding="utf-8"))


def baseline(text, config):
    evidence = {}
    for topic, terms in config["topics"].items():
        spans = []
        for term in terms:
            m = re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I)
            if m:
                spans.append(m.group())
        if spans:
            evidence[topic] = spans
    m = FIRSTHAND.search(text)
    return {"topics": evidence, "firsthand": bool(m), "firsthand_evidence": m.group() if m else None,
            "method": "keyword_v1", "verification_status": "self_reported_or_opinion"}


def rank(rows):
    counts = Counter(t for r in rows for t in r["topics"])
    total = max(1, len(rows))
    max_likes = max((r["likes"] for r in rows), default=0)
    for r in rows:
        words = len(r["text"].split())
        topics = list(r["topics"])
        novelty = sum(1 - counts[t] / total for t in topics) / len(topics) if topics else 0
        components = {"firsthand": float(r["firsthand"]),
                      "specificity": min(1, len(SPECIFIC.findall(r["text"])) / 3),
                      "relevance": min(1, len(topics) / 3), "novelty": novelty,
                      "depth": min(1, words / 100),
                      "engagement": math.log1p(r["likes"]) / math.log1p(max_likes) if max_likes else 0}
        weights = {"firsthand": .25, "specificity": .25, "relevance": .20,
                   "novelty": .15, "depth": .10, "engagement": .05}
        r["score_components"] = components
        r["research_score"] = round(100 * sum(components[k] * weights[k] for k in weights), 2)
    return sorted(rows, key=lambda r: (-r["research_score"], r["id"]))
