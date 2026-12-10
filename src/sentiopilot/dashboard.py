"""Local dashboard for a completed run."""
import json
import sys
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="SentioPilot", layout="wide")
st.title("SentioPilot")
st.caption("From human voices to scientific insights")
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/demo")
try:
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (root / "coded.jsonl").read_text(encoding="utf-8").splitlines()]
except (OSError, ValueError):
    st.error("Run sentiopilot analyze first.")
    st.stop()
a, b, c = st.columns(3)
a.metric("Comments", summary["total_comments"])
b.metric("Firsthand candidates", summary["firsthand_candidates"])
c.metric("Topics", len(summary["topic_counts"]))
st.subheader("Topic counts (overlapping)")
if summary["topic_counts"]:
    st.bar_chart(summary["topic_counts"])
else:
    st.info("No topics coded.")
topic = st.selectbox("Filter ranked evidence", ["All", *summary["topic_counts"]])
firsthand = st.checkbox("Only candidate firsthand accounts")
filtered = [r for r in rows if (topic == "All" or topic in r["topics"]) and (not firsthand or r["firsthand"])]
st.dataframe([{"id": r["id"], "score": r["research_score"], "topics": ", ".join(r["topics"]),
               "method": r["method"], "firsthand": r["firsthand"]} for r in filtered], use_container_width=True)
st.subheader("Coverage and limitations")
st.json(summary.get("collection"))
for item in summary["limitations"]:
    st.write("- " + item)
st.download_button("Download aggregate report", (root / "report.md").read_text(encoding="utf-8"),
                   file_name="report.md", mime="text/markdown")
