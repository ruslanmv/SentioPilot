"""Local data and provenance helpers."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp.replace(path)


def read_comments(path):
    rows = []
    seen = set()
    with Path(path).open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                raise ValueError(f"Line {n}: expected object with text")
            cid = row.get("id") or f"import-{n}"
            if not isinstance(cid, str):
                raise ValueError(f"Line {n}: id must be a string")
            if cid in seen:
                continue
            seen.add(cid)
            likes = row.get("likes", 0)
            if type(likes) is not int or likes < 0:
                raise ValueError(f"Line {n}: likes must be a nonnegative integer")
            rows.append({"id": cid, "text": row["text"], "likes": likes,
                         "parent_id": row.get("parent_id"), "source": row.get("source", "import"),
                         "collected_at": row.get("collected_at")})
    return rows


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
