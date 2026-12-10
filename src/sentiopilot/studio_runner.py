"""Single-entry research orchestration with actual, event-driven progress.

No network calls for demo mode. No credentials in run artifacts.
"""
import json
from pathlib import Path
from importlib.resources import files
from .youtube import video_id, collect, YouTubeClient
from .research import research, FIRST_VIDEO, FIRST_QUESTION
from .agents import load_agents, extend_report
from .storage import write_jsonl, write_json

STAGES = ("collect", "prepare", "cluster", "evidence", "agents", "report")
LABELS = ("Collect comments", "Prepare evidence", "Discover themes",
          "Find key voices", "Specialist analysis", "Assemble report")


def run_studio(output, *, url="", youtube_key="", demo=False, profile="auto",
               backend="lexical", cloud=None, use_ai=False, allow_model_processing=False,
               policy_reviewed=False, max_comments=None, agent_ids=None, progress=None,
               client=None):
    """Run the same research engine used by the CLI and workbench.

    Progress events report completed milestones, not estimated elapsed time.
    """
    def emit(stage, detail, **metrics):
        if progress:
            progress({"stage":stage,"detail":detail,**metrics})
    if not demo and not policy_reviewed:
        raise ValueError("Review platform data policies and obtain any required approvals first.")
    if use_ai and (not allow_model_processing or cloud is None):
        raise ValueError("Connect OllaBridge and confirm permission to process selected evidence.")
    if backend == "cloud" and not use_ai:
        raise ValueError("Cloud embeddings require the connected AI provider.")
    if demo:
        use_ai=False
        backend="lexical"
    else:
        vid=video_id(url)
    output=Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError("Choose a fresh run directory.")
    output.mkdir(parents=True,exist_ok=True)
    profile = ("employment" if demo or vid==video_id(FIRST_VIDEO) else "general") if profile=="auto" else profile
    if profile not in ("general","employment"):
        raise ValueError("Choose a valid research profile.")
    emit("collect","Loading synthetic example" if demo else "Connecting to YouTube")
    if demo:
        rows=json.loads(files("sentiopilot").joinpath("profiles","studio_demo.json").read_text(encoding="utf-8"))
        source=output/"imported.jsonl"
        write_jsonl(source, rows)
        emit("collect",f"{len(rows):,} synthetic records loaded",comments=len(rows))
        manifest=None
    else:
        manifest=collect(client or YouTubeClient(youtube_key),url,output,max_comments,
            progress=lambda n:emit("collect",f"{n:,} comments and replies collected",comments=n))
        if not manifest["records"]:
            raise ValueError("No accessible comments returned. Check video permissions and API quota.")
        source=output/"comments.jsonl"
    question=FIRST_QUESTION if profile=="employment" else "What themes, experiences, disagreements and possible actions emerge from this conversation?"
    def research_progress(stage,detail):
        if stage in ("synthesis","research_saved"):
            stage="evidence"
        emit(stage,detail)
    result=research(source,output,profile,question,backend,cloud=cloud,use_ai=use_ai,
        policy_reviewed=policy_reviewed,allow_model_processing=allow_model_processing,progress=research_progress)
    agents=load_agents(profile)
    chosen=[a for a in agents if agent_ids is None or a["id"] in agent_ids]
    finished=set()
    def agent_progress(agent,status):
        if agent=="editor":
            emit("report","Research editor synthesizing chapters" if status=="running" else "Editorial synthesis finished")
            return
        if status!="running":
            finished.add(agent)
        title=next((a["title"] for a in chosen if a["id"]==agent),agent)
        emit("agents",title+" · "+status,agents_done=len(finished),agents_total=len(chosen))
    emit("agents","Preparing specialist evidence",clusters=len(result["clusters"]),agents_done=0,agents_total=len(chosen))
    extended=extend_report(result,output,agents=agents,selected_ids=agent_ids,cloud=cloud,
        use_ai=use_ai,allow_model_processing=allow_model_processing,policy_reviewed=policy_reviewed,
        progress=agent_progress)
    warnings=[]
    if demo:
        warnings.append("Synthetic demo: not findings about a real video.")
    if manifest and not manifest["completed_requested_traversal"]:
        warnings.append("Partial YouTube collection; review the collection manifest.")
    if use_ai and (result["ai_failures"] or result["overview_method"]!="ollabridge" or
        any(x["status"]!="ollabridge" for x in extended["chapters"]+[extended["editor"]])):
        warnings.append("Some AI outputs were unavailable or rejected; fallback worksheets are labeled.")
    if not use_ai:
        warnings.append("Offline analysis: descriptive clusters and specialist evidence-review worksheets.")
    meta={"demo":demo,"video_id":None if demo else vid,"profile":profile,
          "ai_requested":use_ai,"warnings":warnings}
    write_json(output/"studio.json",meta)
    emit("report","Report and evidence saved locally",complete=True,comments=result["total"],
         clusters=len(result["clusters"]),agents_done=len(chosen),agents_total=len(chosen))
    return {"research":result,"extended":extended,"meta":meta}
