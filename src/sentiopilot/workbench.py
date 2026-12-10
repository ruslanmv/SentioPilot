"""Research dashboard with collection, analysis, evidence explorer and reports."""
import json
import os
import sys
import tempfile
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from sentiopilot.youtube import YouTubeClient, collect
from sentiopilot.research import research, FIRST_VIDEO, FIRST_QUESTION
from sentiopilot.cloud import OllaBridge
from sentiopilot.pairing import pair, normalize_base
from sentiopilot.agent_ui import render_agents
from sentiopilot.agents import case_source
from importlib.resources import files

st.set_page_config(page_title="SentioPilot | Research intelligence", page_icon="🔎", layout="wide")
st.markdown("""<style>
.block-container {max-width: 1350px; padding-top: 2rem;}
[data-testid="stMetric"] {border:1px solid #8892a633;border-radius:14px;padding:18px;}
[data-testid="stSidebar"] {border-right:1px solid #8892a633;}
</style>""", unsafe_allow_html=True)
st.title("SentioPilot")
st.caption("RESEARCH INTELLIGENCE  /  From human voices to scientific insights")
if "research_root" not in st.session_state:
    st.session_state.research_root = str(Path(sys.argv[1]) if len(sys.argv)>1 else Path("results/first-video"))
with st.sidebar:
    st.header("Research workspace")
    with st.expander("OllaBridge Cloud connection"):
        server = st.text_input("Server URL", "https://app.ollabridge.com")
        model_name = st.text_input("Model", os.getenv("OLLABRIDGE_MODEL", "qwen2.5:1.5b"))
        code = st.text_input("Device pairing code", type="password")
        if st.button("Pair device"):
            try:
                base, token = pair(code, server)
                st.session_state.cloud_base = base
                st.session_state.cloud_token = token
                st.success("Device paired for this session.")
            except (ValueError, RuntimeError) as exc:
                st.error(str(exc))
        if st.button("Discover models"):
            try:
                base = normalize_base(server)
                token = st.session_state.get("cloud_token") if st.session_state.get("cloud_base") == base else None
                cloud = OllaBridge(base=base, model=model_name, key=token)
                st.session_state.available_models = [m["id"] for m in cloud.models().get("data", [])]
            except (ValueError, RuntimeError, KeyError) as exc:
                st.error(str(exc))
        if st.session_state.get("available_models"):
            model_name = st.selectbox("Available model", st.session_state.available_models)
        if st.button("Disconnect session"):
            st.session_state.pop("cloud_token", None)
            st.session_state.pop("cloud_base", None)
            st.session_state.pop("available_models", None)
    mode = st.radio("Source", ["First case report", "Existing run", "YouTube video", "Import JSONL"],
                    index=1 if (Path(st.session_state.research_root)/"research.json").exists() else 0)
    root = Path(st.text_input("Results directory", st.session_state.research_root))
    if mode in ("YouTube video", "Import JSONL"):
        question = st.text_area("Research question", FIRST_QUESTION)
        profile = st.selectbox("Codebook", ["employment", "general"])
        backend = st.selectbox("Similarity engine", ["lexical", "semantic", "cloud"],
                               help="Lexical: TF-IDF; semantic: multilingual local model; cloud: OllaBridge embeddings")
        use_ai = st.checkbox("Generate insights with OllaBridge Cloud", value=True)
        allow = st.checkbox("I have reviewed privacy and have permission to send selected text to the model")
        policy = st.checkbox("I have reviewed YouTube terms and obtained required analytics/data-processing approvals")
        if mode == "YouTube video":
            url = st.text_input("Video URL", FIRST_VIDEO)
            key = st.text_input("YouTube API key", type="password", placeholder="Or set YOUTUBE_API_KEY")
            limit = st.number_input("Maximum records (0 = all accessible)", min_value=0, value=0, step=100)
        else:
            upload = st.file_uploader("JSONL with id, text and optional likes/source", type=["jsonl"])
        if st.button("Run research", type="primary", use_container_width=True):
            try:
                if (use_ai or backend == "cloud") and not allow:
                    raise ValueError("Cloud processing requires explicit permission")
                if mode == "YouTube video" and not policy:
                    raise ValueError("Review platform policies and obtain required approval before analysis")
                cloud = None
                if use_ai or backend == "cloud":
                    base = normalize_base(server)
                    token = st.session_state.get("cloud_token") if st.session_state.get("cloud_base") == base else None
                    cloud = OllaBridge(base=base, model=model_name, key=token)
                with st.spinner("Collecting and clustering comments; generating research insights…"):
                    if mode == "YouTube video":
                        manifest = collect(YouTubeClient(key or os.getenv("YOUTUBE_API_KEY")), url, root, int(limit) or None)
                        if not manifest["records"]:
                            raise ValueError("No comments collected; check collection.json")
                        source = root / "comments.jsonl"
                        research(source, root, profile, question, backend, cloud=cloud, use_ai=use_ai,
                                 policy_reviewed=policy, allow_model_processing=allow)
                    else:
                        if upload is None:
                            raise ValueError("Upload JSONL first")
                        if root.joinpath("collection.json").exists():
                            raise ValueError("Use a new results directory for imported data")
                        root.mkdir(parents=True, exist_ok=True)
                        # Keep a local source copy so input provenance and evidence can be audited.
                        source = root / "imported.jsonl"
                        if source.exists():
                            raise ValueError("Use a new results directory")
                        source.write_bytes(upload.getvalue())
                        research(source, root, profile, question, backend, cloud=cloud, use_ai=use_ai,
                                 policy_reviewed=policy, allow_model_processing=allow)
                    st.session_state.research_root = str(root)
                st.success("Research complete")
            except Exception as exc:
                st.error(str(exc))
    st.divider()
    st.caption("Model: " + os.getenv("OLLABRIDGE_MODEL", "qwen2.5:1.5b"))
    st.caption("Local evidence • explicit cloud consent • exploratory findings")

if mode == "First case report":
    case = json.loads(files("sentiopilot").joinpath("profiles", "first_case_report.json").read_text(encoding="utf-8"))
    st.subheader(case["title"])
    st.warning(case["method"])
    st.link_button("Open source video", case["video"])
    a,b,c = st.columns(3)
    a.metric("Selected accounts", case["sample_size"])
    b.metric("Primary themes", len(case["counts"]))
    c.metric("Findings", len(case["findings"]))
    tab1,tab2,tab3,tab4 = st.tabs(["Research overview", "Evidence register", "Limitations", "Extended report"])
    with tab1:
        fig = px.bar(pd.DataFrame(case["counts"]), x="count", y="theme", orientation="h",
                     color="theme", color_discrete_sequence=px.colors.qualitative.Safe)
        fig.update_layout(showlegend=False, xaxis_title="Selected accounts (not population shares)", yaxis_title="")
        st.plotly_chart(fig,use_container_width=True)
        for finding in case["findings"]:
            with st.container(border=True):
                st.markdown("**" + finding["title"] + "**")
                st.write(finding["insight"])
                st.markdown("**Suggested action**")
                st.write(finding["action"])
                st.caption("Evidence: " + ", ".join(finding["ids"]))
    with tab2:
        theme = st.selectbox("Primary theme", ["All", *[x["theme"] for x in case["counts"]]])
        for item in case["evidence"]:
            if theme == "All" or item["theme"] == theme:
                with st.container(border=True):
                    st.caption(item["id"] + " · " + item["theme"])
                    st.write(item["paraphrase"])
    with tab3:
        for item in case["limitations"]:
            st.write("• " + item)
    with tab4:
        render_agents(case_source(), Path("results/case-extended"), server, model_name, "curated")
    st.download_button("Download structured case report", json.dumps(case,ensure_ascii=False,indent=2),
                       "first_case_report.json","application/json")
    st.stop()

try:
    result = json.loads((root / "research.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    st.info("Select YouTube video or import a dataset to begin. Existing research runs can also be opened here.")
    st.markdown("### First case study: AI and professional displacement")
    st.write(FIRST_QUESTION)
    st.link_button("Open source video", FIRST_VIDEO)
    st.stop()
st.subheader(result["question"])
if result.get("coverage") and not result["coverage"].get("completed_requested_traversal"):
    st.warning("Partial collection. Review the coverage manifest before interpreting findings.")
if result["ai_failures"]:
    st.warning(f"{result['ai_failures']} AI cluster summaries fell back to the descriptive baseline.")
a,b,c,d=st.columns(4)
a.metric("Comments analyzed", result["total"])
b.metric("Conversation clusters", len(result["clusters"]))
c.metric("Evidence selections", sum(len(x["evidence"]) for x in result["clusters"]))
d.metric("AI-coded clusters", sum(x["method"]=="ollabridge" for x in result["clusters"]))
overview, explorer, evidence, report, extended = st.tabs(["Overview", "Cluster atlas", "Evidence explorer", "Research report", "Extended report"])
clusters=result["clusters"]
by_id={x["id"]:x for x in clusters}
with overview:
    st.subheader("Where the conversation is going")
    if result.get("overview"):
        o = result["overview"]
        with st.container(border=True):
            st.write(o["title"])
            st.write(o["insight"])
            st.markdown("**Priority action**")
            st.write(o["action"])
            st.caption(o["caveat"] + " | " + result["overview_method"])
    frame=pd.DataFrame([{"Cluster":x["id"],"Comments":x["count"],"Direction":x["insight"]["title"]} for x in clusters])
    fig=px.bar(frame,x="Comments",y="Cluster",orientation="h",color="Cluster",hover_data=["Direction"],
               color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(showlegend=False,yaxis={"autorange":"reversed"},margin=dict(l=0,r=0,t=10,b=0))
    st.plotly_chart(fig,use_container_width=True)
    for x in clusters:
        with st.container(border=True):
            st.markdown(f"**{x['id']} · {x['share']:.1%} of analyzed comments**")
            st.write(x["insight"]["title"])
            st.write(x["insight"]["direction"])
            st.caption("Method: "+x["method"])
with explorer:
    st.subheader("Conversation similarity map")
    points=pd.DataFrame(result["points"])
    fig=px.scatter(points,x="x",y="y",color="cluster",hover_data=["score"],color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(xaxis_title="Projection 1",yaxis_title="Projection 2")
    st.plotly_chart(fig,use_container_width=True)
    st.caption("Illustrative 2D projection. Proximity is approximate; original-vector cosine similarity is used for neighbors.")
    selected=st.selectbox("Inspect a cluster",list(by_id))
    x=by_id[selected]
    st.write(x["insight"]["title"])
    st.write("Key terms: "+", ".join(x["terms"]))
    st.json(x["topics"])
with evidence:
    st.subheader("Evidence behind the findings")
    selected=st.selectbox("Evidence cluster",list(by_id),key="evidence_cluster")
    x=by_id[selected]
    st.write(x["insight"]["insight"])
    st.caption("Private source excerpts. Do not republish identifying material without review.")
    for item in x["evidence"]:
        with st.container(border=True):
            st.markdown(f"**{item['reason'].title()} · Research score {item['score']:.1f}**")
            st.text(item["text"])
            st.caption(f"Evidence ID: {item['id']} | Likes: {item['likes']} | Centrality: {item['centrality']:.2f}")
            if item["id"] in x["insight"]["evidence_ids"]:
                st.caption("Referenced by cluster insight")
            if item["similar"]:
                st.write("Nearest comments (cosine similarity)")
                with st.expander("Read similar comments", expanded=False):
                    for neighbor in item["similar"]:
                        st.caption(f"Similarity {neighbor['similarity']:.3f} · Evidence ID {neighbor['id']}")
                        if "text" in neighbor:
                            st.text(neighbor["text"])
                        st.divider()
    source_path = root / "comments.jsonl"
    if not source_path.exists():
        source_path = root / "imported.jsonl"
    if source_path.exists():
        with st.expander("Inspect any evidence or neighboring comment"):
            lookup = st.text_input("Exact comment ID")
            if lookup:
                from sentiopilot.storage import read_comments
                match = next((r for r in read_comments(source_path) if r["id"] == lookup), None)
                if match:
                    st.text(match["text"])
                else:
                    st.info("ID not found in local source")
with report:
    st.subheader("Findings and recommended next actions")
    if result.get("overview"):
        with st.container(border=True):
            st.markdown("**Executive synthesis**")
            st.write(result["overview"]["insight"])
            st.write(result["overview"]["action"])
            st.caption(result["overview"]["caveat"])
            st.write("Evidence IDs: " + ", ".join(result["overview"]["evidence_ids"]))
    for x in clusters:
        with st.container(border=True):
            st.markdown(f"**{x['id']} — {x['insight']['title']}**")
            st.write(x["insight"]["insight"])
            st.markdown("**Suggested next action**")
            st.write(x["insight"]["action"])
            st.caption(x["insight"]["caveat"])
            st.write("Evidence IDs: "+", ".join(x["insight"]["evidence_ids"]))
    st.subheader("Methodology & limitations")
    st.write(f"Backend: {result['backend']} | Silhouette: {result['silhouette']}")
    for item in result["limitations"]:
        st.write("• "+item)
    with st.expander("Collection provenance"):
        st.json(result["coverage"])
    st.download_button("Download local research report", (root/"research_report.md").read_text(encoding="utf-8"),
                       file_name="research_report.md",mime="text/markdown")

with extended:
    render_agents(result, root, server, model_name, "computed")
