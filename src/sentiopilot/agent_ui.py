"""Streamlit controls for extending reports and inspecting chapter evidence."""
import json
from pathlib import Path
from importlib.resources import files
import streamlit as st
from sentiopilot.agents import load_agents, extend_report, fingerprint, render_extended
from sentiopilot.cloud import OllaBridge
from sentiopilot.pairing import normalize_base


def render_agents(source, output, server, model_name, namespace):
    st.subheader("Specialist research team")
    st.caption("Add analytical chapters to this source without repeating comment collection or clustering.")
    output=Path(output)
    with st.container(border=True):
        profile=st.selectbox("Agent profile",["employment","general"],key=namespace+"_profile")
        custom=st.file_uploader("Optional custom agent JSON",type=["json"],key=namespace+"_config")
        try:
            config=json.loads(custom.getvalue()) if custom else None
            agents=load_agents(profile,config)
        except (ValueError,TypeError) as exc:
            st.error(str(exc))
            return
        by_id={a["id"]:a for a in agents}
        ids=st.multiselect("Choose specialist chapters",list(by_id),default=list(by_id),
                           format_func=lambda i:by_id[i]["title"],key=namespace+"_agents_"+fingerprint(agents)[:12])
        with st.expander("Meet the research team"):
            for a in agents:
                st.markdown("**"+a["title"]+"**")
                st.text(a["role"]+" — "+a["focus"])
        use_ai=st.checkbox("Use OllaBridge Cloud for specialist writing",value=True,key=namespace+"_ai")
        allow=st.checkbox("I have permission to send selected evidence to this model",key=namespace+"_allow")
        reviewed=st.checkbox("Applicable YouTube policy and approvals reviewed",key=namespace+"_policy")
        fresh=st.checkbox("Regenerate all selected chapters (discard previous extension)",key=namespace+"_fresh")
        if st.button("Generate / extend report",type="primary",key=namespace+"_run",disabled=not ids):
            try:
                cloud=None
                if use_ai:
                    if not allow:
                        raise ValueError("Confirm permission before cloud processing")
                    base=normalize_base(server)
                    token=st.session_state.get("cloud_token") if st.session_state.get("cloud_base")==base else None
                    cloud=OllaBridge(base=base,model=model_name,key=token)
                status=st.empty()
                with st.spinner("Specialists reviewing evidence and composing chapters…"):
                    result=extend_report(source,output,agents=agents,selected_ids=ids,cloud=cloud,use_ai=use_ai,
                        allow_model_processing=allow,policy_reviewed=reviewed,resume=not fresh,
                        progress=lambda agent,state:status.text(f"{agent}: {state}"))
                status.empty()
                st.success("Extended report saved locally.")
            except (ValueError,RuntimeError,OSError,KeyError) as exc:
                st.error(str(exc))
    path=output/"extended_report.json"
    bundled = not path.exists() and namespace == "curated"
    if not path.exists() and not bundled:
        st.info("Select agents and generate the extended report. Offline mode creates evidence-review worksheets.")
        return
    try:
        if bundled:
            report=json.loads(files("sentiopilot").joinpath("profiles","first_case_extended_example.json").read_text(encoding="utf-8"))
            st.info("Showing the bundled, manually authored example. Generate your own agent report above to replace this view.")
        else:
            report=json.loads(path.read_text(encoding="utf-8"))
        if not bundled and report["source_hash"]!=fingerprint(source):
            st.warning("The saved extension belongs to a different source. Generate a new extension.")
            return
    except (ValueError,OSError,KeyError):
        st.error("Cannot read the saved extended report.")
        return
    a,b,c=st.columns(3)
    a.metric("Chapters",len(report["chapters"]))
    b.metric("AI-written chapters",sum(x["status"]=="ollabridge" for x in report["chapters"]))
    c.metric("Evidence pool",report["evidence_pool_size"])
    if any(x["status"]=="fallback" for x in report["chapters"]+[report["editor"]]):
        st.warning("Some model responses failed validation or were unavailable. Those chapters are visibly marked as fallback worksheets.")
    chapters=report["chapters"]+[report["editor"]]
    choice=st.selectbox("Read a chapter",range(len(chapters)),
                       format_func=lambda i:f"{i+1:02d} · {chapters[i]['title']}",key=namespace+"_chapter")
    chapter=chapters[choice]
    st.caption(chapter.get("role","Research editor")+" | "+chapter["status"]+" | "+str(chapter.get("model") or "offline"))
    st.subheader(chapter["title"])
    st.text(chapter["summary"])
    evidence={e["id"]:e for e in report["evidence"]}
    for kind,label in [("paragraphs","Analysis"),("actions","Recommended next steps")]:
        st.markdown("**"+label+"**")
        for j,statement in enumerate(chapter[kind],1):
            with st.container(border=True):
                st.text(statement["text"])
                with st.expander("Supporting evidence "+str(j)):
                    for eid in statement["evidence_ids"]:
                        e=evidence[eid]
                        st.caption(eid+" · "+e["group"]+" · "+e["kind"])
                        st.text(e["text"])
    st.caption("Caveat: "+chapter["caveat"])
    with st.expander("Research limitations"):
        for limit in report["limitations"]:
            st.text("• "+limit)
    st.download_button("Download all chapters (Markdown)",render_extended(report),
                       file_name="extended_report.md",mime="text/markdown",key=namespace+"_md")
    st.download_button("Download structured private evidence (JSON)",json.dumps(report,ensure_ascii=False,indent=2),
                       file_name="extended_report.json",mime="application/json",key=namespace+"_json")
