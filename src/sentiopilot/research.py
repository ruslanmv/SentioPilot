"""Single-video research workflow: vectorization, clustering, evidence and synthesis."""
import json
import math
from collections import Counter
from pathlib import Path
from .storage import read_comments, write_json, digest, now
from .pipeline import analyze
from .cloud import OllaBridge, CloudError, redact

FIRST_VIDEO = "https://m.youtube.com/watch?v=481aTyNjJwM"
FIRST_QUESTION = "How do people describe job displacement, AI-related uncertainty and possible responses?"


def cluster_vectors(texts, backend="lexical", cloud=None, k=None):
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import normalize
    from sklearn.decomposition import TruncatedSVD
    n = len(texts)
    if not n:
        raise ValueError("No nonempty comments available for research")
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=12000,
                                 token_pattern=r"(?u)\b\w+\b", sublinear_tf=True)
    try:
        lexical = vectorizer.fit_transform(texts)
        words = vectorizer.get_feature_names_out()
    except ValueError:
        lexical = None
        words = []
    if backend == "semantic":
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ValueError("Install sentiopilot[semantic] for local semantic embeddings") from None
        model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        vectors = np.asarray(model.encode(texts, normalize_embeddings=True, show_progress_bar=False))
    elif backend == "cloud":
        if cloud is None:
            raise ValueError("Cloud embeddings require OllaBridge and explicit model-processing consent")
        vectors = np.asarray([cloud.embed(t) for t in texts], dtype=float)
    elif backend == "lexical":
        if lexical is None:
            raise ValueError("No lexical features; use a semantic embedding backend")
        vectors = lexical
    else:
        raise ValueError("Unknown embedding backend")
    if len(vectors.shape) != 2 or vectors.shape[0] != n or vectors.shape[1] < 1:
        raise ValueError("Embedding provider returned invalid dimensions")
    if not np.isfinite(vectors.data if hasattr(vectors, "toarray") else vectors).all():
        raise ValueError("Embeddings contain nonfinite values")
    vectors = normalize(vectors)
    if k is not None and not 1 <= k <= n:
        raise ValueError("Cluster count must be between 1 and comment count")
    best = None
    if n >= 3 and k is None:
        candidates = range(2, min(10, n - 1) + 1)
    else:
        candidates = [k or 1]
    for count in candidates:
        km = KMeans(n_clusters=count, random_state=42, n_init=10)
        labels = km.fit_predict(vectors)
        actual = len(set(labels))
        if actual < 2 or actual >= n:
            quality = -1.0
        else:
            quality = float(silhouette_score(vectors, labels, metric="cosine", sample_size=min(2000, n), random_state=42))
        if best is None or quality > best[0]:
            best = (quality, labels, km.cluster_centers_)
    quality, labels, centers = best
    if k is None and quality <= 0:
        km = KMeans(n_clusters=1, random_state=42, n_init=10)
        labels = km.fit_predict(vectors)
        centers = km.cluster_centers_
        quality = None
    elif quality == -1:
        quality = None
    if min(vectors.shape) >= 2:
        projection = TruncatedSVD(n_components=2, random_state=42).fit_transform(vectors)
        if projection.shape[1] < 2:
            projection = np.column_stack((projection, np.zeros(n)))
    else:
        projection = np.zeros((n, 2))
    return vectors, labels, centers, lexical, words, projection, quality


def pick_evidence(indices, vectors, center, rows, coded, limit=6):
    import numpy as np
    from sklearn.metrics.pairwise import cosine_similarity
    local = vectors[indices]
    similarities = cosine_similarity(local, center.reshape(1, -1)).ravel()
    positions = {i: p for p, i in enumerate(indices)}
    chosen = []
    seen = set()

    def add(i, reason):
        key = " ".join(rows[i]["text"].lower().split())
        if key in seen or len(chosen) >= limit:
            return
        seen.add(key)
        chosen.append((i, reason))

    add(indices[int(np.argmax(similarities))], "representative")
    for i in sorted(indices, key=lambda x: (-coded[rows[x]["id"]]["research_score"], rows[x]["id"]))[:2]:
        add(i, "high research significance")
    firsthand = [i for i in indices if coded[rows[i]["id"]]["firsthand"]]
    if firsthand:
        add(min(firsthand, key=lambda x: (rows[x]["likes"], -coded[rows[x]["id"]]["research_score"])),
            "low-engagement firsthand candidate")
    add(indices[int(np.argmin(similarities))], "peripheral perspective")
    for i in sorted(indices, key=lambda x: -similarities[positions[x]]):
        add(i, "additional representative")
        if len(chosen) >= limit:
            break
    evidence = []
    for i, reason in chosen:
        sims = cosine_similarity(vectors[i:i+1], local).ravel()
        neighbors = []
        for pos in np.argsort(-sims, kind="stable"):
            j = indices[int(pos)]
            if j != i and len(neighbors) < 3:
                neighbors.append({"id": rows[j]["id"], "similarity": round(float(sims[pos]), 3),
                                  "text": rows[j]["text"], "likes": rows[j]["likes"]})
        record = rows[i]
        evidence.append({"id": record["id"], "text": record["text"], "likes": record["likes"],
                         "score": coded[record["id"]]["research_score"], "reason": reason,
                         "centrality": round(float(similarities[positions[i]]), 3),
                         "similar": neighbors})
    return evidence


def offline_insight(terms, evidence, topic_counts):
    topic = next(iter(topic_counts), None)
    title = ", ".join(terms[:3]) or "Unlabelled cluster"
    return {"title": title, "direction": ("Most frequent coded topic: " + topic) if topic else "No predefined topic dominates",
            "insight": "This cluster groups textually similar comments; review the excerpts for recurring and divergent experiences.",
            "action": "Manually code a balanced sample, including low-engagement and peripheral evidence, before deciding on an intervention.",
            "caveat": "No AI synthesis was accepted; terms and topic counts are descriptive, not verified claims.",
            "evidence_ids": [e["id"] for e in evidence[:2]]}


def research(source, output, profile_name="employment", question=FIRST_QUESTION, backend="lexical",
             k=None, cloud=None, use_ai=False, policy_reviewed=False, allow_model_processing=False, progress=None):
    import numpy as np
    source, output = Path(source), Path(output)
    if (use_ai or backend == "cloud") and not allow_model_processing:
        raise ValueError("Cloud processing requires explicit consent after privacy and platform review")
    if (use_ai or backend == "cloud") and cloud is None:
        cloud = OllaBridge()
    if progress:
        progress('prepare', 'Reading and coding unique comments')
    # Existing baseline handles API provenance, retention and policy gates.
    baseline = analyze(source, output, profile_name, policy_reviewed=policy_reviewed)
    original = read_comments(source)
    rows = [r for r in original if r["text"].strip()]
    if not rows:
        raise ValueError("No nonempty comments to cluster")
    coded = {r["id"]: r for r in (json.loads(line) for line in (output / "coded.jsonl").read_text(encoding="utf-8").splitlines())}
    if progress:
        progress('cluster', f'Computing {backend} vectors for {len(rows):,} comments')
    vectors, labels, centers, lexical, words, coords, quality = cluster_vectors(
        [r["text"] for r in rows], backend, cloud, k)
    groups = sorted(set(int(x) for x in labels), key=lambda x: (-int((labels == x).sum()), x))
    clusters, points, failures = [], [], 0
    for order, label in enumerate(groups, 1):
        idx = [i for i, value in enumerate(labels) if int(value) == label]
        cid = f"C{order:02d}"
        if progress:
            progress("evidence", f"Reviewing cluster {order} of {len(groups)} ({len(idx):,} comments)")
        terms = []
        if lexical is not None:
            weights = np.asarray(lexical[idx].mean(axis=0)).ravel()
            terms = [str(words[i]) for i in np.argsort(-weights)[:8] if weights[i] > 0]
        topics = dict(Counter(t for i in idx for t in coded[rows[i]["id"]]["topics"]).most_common())
        evidence = pick_evidence(idx, vectors, centers[label], rows, coded)
        insight = offline_insight(terms, evidence, topics)
        method = "descriptive_baseline"
        if use_ai:
            try:
                # Model sees run-local evidence aliases, not platform comment IDs.
                aliases = {f"E{j+1}": e["id"] for j, e in enumerate(evidence)}
                aliased = [{"id": alias, "text": e["text"]} for alias, e in zip(aliases, evidence)]
                insight = cloud.cluster_insight(aliased, len(idx), terms, question)
                insight["evidence_ids"] = [aliases[x] for x in insight["evidence_ids"]]
                method = "ollabridge"
            except (CloudError, ValueError, KeyError, IndexError, TypeError, AttributeError):
                failures += 1
        clusters.append({"id": cid, "count": len(idx), "share": len(idx)/len(rows), "terms": terms,
                         "topics": topics, "firsthand_candidates": sum(coded[rows[i]["id"]]["firsthand"] for i in idx),
                         "evidence": evidence, "insight": insight, "method": method})
        points.extend({"id": rows[i]["id"], "cluster": cid, "x": float(coords[i, 0]),
                       "y": float(coords[i, 1]), "score": coded[rows[i]["id"]]["research_score"]}
                      for i in idx)
    if progress:
        progress('synthesis', 'Combining representative evidence across clusters')
    # Cross-cluster synthesis uses a balanced set of selected evidence, not just the largest cluster.
    cross = [c["evidence"][0] for c in clusters]
    overview = {"title": "Conversation directions", "direction": "Compare the cluster findings below.",
                "insight": "Cluster sizes describe this corpus. Distinct groups may express competing views.",
                "action": "Review the evidence from each cluster and validate the proposed actions with a broader sample.",
                "caveat": "Descriptive overview; no accepted cross-cluster AI synthesis.",
                "evidence_ids": [e["id"] for e in cross]}
    overview_method = "descriptive_baseline"
    if use_ai:
        try:
            aliases = {f"E{j+1}": e["id"] for j, e in enumerate(cross)}
            selected = [{"id": a, "text": e["text"]} for a, e in zip(aliases, cross)]
            overview = cloud.cluster_insight(selected, len(rows), [],
                "Cross-cluster synthesis: " + question + " Compare perspectives, identify tensions and propose a prioritized next action. These excerpts are balanced examples, not proportional samples.")
            overview["evidence_ids"] = [aliases[x] for x in overview["evidence_ids"]]
            overview_method = "ollabridge"
        except (CloudError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            pass
    report = {"question": question, "overview": overview, "overview_method": overview_method, "created_at": now(), "source_sha256": digest(source),
              "coverage": baseline["collection"], "total": len(rows), "empty_excluded": len(original)-len(rows),
              "backend": backend, "silhouette": quality, "ai_requested": use_ai,
              "model": cloud.model if use_ai else None,
              "embedding_model": cloud.embedding_model if backend == "cloud" else (
                  "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" if backend == "semantic" else "tfidf_1_2gram"),
              "ai_failures": failures, "clusters": clusters, "points": points,
              "limitations": baseline["limitations"] + [
                  "Clusters are exploratory algorithmic groupings, not validated social categories.",
                  "2D projection distorts distances; similar comments use original vectors.",
                  "Evidence selection is purposive and limited, not a random sample.",
                  "AI insights require human review; evidence references do not establish factual truth.",
                  "Research direction is inferred from sampled language, not population sentiment."]}
    write_json(output / "research.json", report)
    (output / "research_report.md").write_text(render_report(report), encoding="utf-8")
    if progress:
        progress("research_saved", "Cluster report saved")
    return report


def render_report(report):
    """Aggregate report with local evidence IDs; no full comments or platform handles."""
    lines = ["# SentioPilot | Research intelligence", "", report["question"], "",
             f"Analyzed nonempty comments: {report['total']} | Clusters: {len(report['clusters'])}",
             f"Embedding backend: {report['backend']} | AI fallbacks: {report['ai_failures']}",
             "", "## Executive overview", ""]
    if report.get("overview"):
        overview = report["overview"]
        lines += [overview["title"], "", overview["insight"], "", "**Priority action:** " + overview["action"],
                  "", "**Caveat:** " + overview["caveat"], "",
                  "Evidence IDs: " + ", ".join(overview["evidence_ids"]), "",
                  "Synthesis method: " + report["overview_method"], ""]
    for c in report["clusters"]:
        i = c["insight"]
        lines += [f"- {c['id']} ({c['count']} comments, {c['share']:.1%}): {i['title']} — {i['direction']}"]
    lines += ["", "## Findings and recommended actions", ""]
    for c in report["clusters"]:
        i = c["insight"]
        lines += [f"### {c['id']} — {i['title']}", "", f"Method: {c['method']}", "",
                  i["insight"], "", "**Suggested action:** " + i["action"], "",
                  "**Caveat:** " + i["caveat"], "", "Evidence IDs: " + ", ".join(i["evidence_ids"]), ""]
    lines += ["## Limitations", ""] + ["- " + x for x in report["limitations"]]
    lines += ["", "Private local evidence is in research.json. Remove identifying IDs and review claims before sharing.", ""]
    return "\n".join(lines)
