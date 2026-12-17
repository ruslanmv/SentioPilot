"""Local-only HTTP API for the React research studio."""
import json
import hmac
import os
import re
import threading
import uuid
import webbrowser
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .studio_runner import run_studio
from .cloud import OllaBridge, DEFAULT_BASE
from .pairing import pair, save_token, load_token
from .youtube import video_id
from .channel import ChannelSession

class RunInput(BaseModel):
    url: str = Field(default="", max_length=2048)
    demo: bool = False
    owner_video: bool = False
    youtube_key: str = Field(default="", max_length=500)
    use_ai: bool = False
    policy_reviewed: bool = False
    allow_model_processing: bool = False
    model: str = Field(default="qwen2.5:1.5b", max_length=200)
    profile: str = "auto"
    backend: str = "lexical"
    max_comments: int | None = Field(default=None, ge=1)

class PairInput(BaseModel):
    code: str = Field(max_length=32)

def checkout_root():
    """Find an editable source checkout independently of the working directory."""
    candidate = Path(__file__).resolve().parents[2]
    return candidate if (candidate / "pyproject.toml").is_file() and (candidate / "web").is_dir() else None


def default_results_dir():
    if os.environ.get("SENTIO_RESULTS"):
        return Path(os.environ["SENTIO_RESULTS"])
    checkout = checkout_root()
    if checkout:
        return checkout / "results" / "web"
    return Path.home() / ".sentiopilot" / "results"


def resolve_static():
    """Prefer explicit configuration, then the wheel's bundled UI, then a source build."""
    if os.environ.get("SENTIO_WEB_DIST"):
        return Path(os.environ["SENTIO_WEB_DIST"]).resolve()
    packaged = Path(__file__).resolve().with_name("web_dist")
    if (packaged / "index.html").is_file():
        return packaged
    checkout = checkout_root()
    return checkout / "web" / "dist" if checkout else packaged


def create_app(root=None, static=None, runner=run_studio, hosted_mode="local", access_key="", *, allow_unconfigured_private=False, trusted_private_proxy=False, isolated_session=False):
    if hosted_mode not in ("local","demo","private"):
        raise ValueError("Invalid hosting mode")
    if trusted_private_proxy and hosted_mode != "private":
        raise ValueError("Trusted proxy access is only for private hosting")
    if isolated_session and not (hosted_mode=="private" and trusted_private_proxy):
        raise ValueError("Isolated sessions require an authenticated private dispatcher")
    requires_access_key = hosted_mode == "private" and not trusted_private_proxy
    configuration_required = requires_access_key and len(access_key)<24
    if configuration_required and not allow_unconfigured_private:
        raise ValueError("Private hosting requires a random access key of at least 24 characters")
    root=Path(root if root is not None else default_results_dir()).resolve()
    root.mkdir(parents=True,exist_ok=True)
    static=Path(static if static is not None else resolve_static()).resolve()
    app=FastAPI(title="SentioPilot local API",docs_url=None,redoc_url=None,openapi_url=None)
    if hosted_mode=="local":
        app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
    lock=threading.Lock()
    jobs={}
    session_token = ""
    def cloud_key():
        return session_token if isolated_session else (session_token or os.getenv("OLLABRIDGE_API_KEY") or load_token(DEFAULT_BASE))
    app.state.has_active_run = lambda: any(j["status"]=="running" for j in list(jobs.values()))
    channel = ChannelSession()
    owner_storage = tempfile.TemporaryDirectory(prefix="sentiopilot-channel-") if hosted_mode == "local" else None
    owner_runs = set()
    @app.middleware("http")
    async def protect(request:Request, call_next):
        if request.url.path.startswith("/api/"):
            if configuration_required and request.url.path!="/api/bootstrap":
                return JSONResponse({"detail":"Workspace configuration required"},status_code=503,headers={"Cache-Control":"no-store"})
            if requires_access_key and request.url.path!="/api/bootstrap" and not hmac.compare_digest(request.headers.get("x-sentio-access","").encode(),access_key.encode()):
                return JSONResponse({"detail":"Private workspace access key required"},status_code=401,headers={"Cache-Control":"no-store"})
            if request.headers.get("sec-fetch-site")=="cross-site":
                return JSONResponse({"detail":"Cross-site requests denied"},status_code=403)
            if request.method not in ("GET","HEAD") and request.headers.get("x-sentiopilot")!="local":
                return JSONResponse({"detail":"Local client header required"},status_code=403)
        response=await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"]="no-store"
        response.headers["X-Content-Type-Options"]="nosniff"
        return response

    def folder(run_id):
        if not re.fullmatch(r"[a-f0-9]{32}",run_id):
            raise HTTPException(404,"Unknown run")
        if run_id in owner_runs:
            if not channel.connected():
                raise HTTPException(403,"Reconnect your channel or start a new analysis.")
            p=Path(owner_storage.name)/run_id
        else:
            p=root/run_id
        if p.is_symlink():
            raise HTTPException(404,"Unknown run")
        return p

    def read_report(run_id):
        p=folder(run_id)
        try:
            meta=json.loads((p/"studio.json").read_text())
            research=json.loads((p/"research.json").read_text())
            coverage=research.get("coverage") or {}
            if (hosted_mode=="demo" and not meta.get("demo")) or (hosted_mode=="private" and meta.get("demo")):
                raise HTTPException(404,"Report not available")
            if coverage.get("source")=="youtube_api":
                stamp=coverage.get("collected_at")
                if not stamp or datetime.now(timezone.utc)-datetime.fromisoformat(stamp)>=timedelta(days=30):
                    raise HTTPException(410,"Stored API data has expired. Refresh or delete this run.")
            extended=json.loads((p/"extended_report.json").read_text())
            return {"meta":meta,"research":research,"extended":extended}
        except (OSError,ValueError,TypeError):
            raise HTTPException(404,"Report not available") from None

    @app.get("/api/bootstrap")
    def bootstrap():
        result = {"mode":hosted_mode,"requires_access_key":requires_access_key}
        if configuration_required:
            result["configuration_required"] = True
        return result

    @app.get("/api/health")
    def health():
        return {"status":"ok"}

    @app.get("/api/settings")
    def settings():
        if hosted_mode=="demo":
            return {"youtube_configured":False,"cloud_configured":False,"model":"offline","server":DEFAULT_BASE}
        return {"youtube_configured":not isolated_session and bool(os.getenv("YOUTUBE_API_KEY")),
                "cloud_configured":bool(cloud_key()),
                "model":os.getenv("OLLABRIDGE_MODEL","qwen2.5:1.5b"),"server":DEFAULT_BASE}

    def local_channel():
        if hosted_mode != "local":
            raise HTTPException(403,"My Channel is available only in the local studio.")
        return channel

    def clear_owner_runs():
        # Called under the job lock, with no active run.
        for rid in list(owner_runs):
            path = Path(owner_storage.name)/rid
            if path.exists():
                shutil.rmtree(path)
            jobs.pop(rid, None)
            owner_runs.discard(rid)

    @app.get("/api/channel/status")
    def channel_status():
        return {"available": hosted_mode == "local" and channel.configured,
                "connected": hosted_mode == "local" and channel.connected()}

    @app.post("/api/channel/connect")
    def channel_connect(request: Request):
        local_channel()
        if request.url.hostname != "127.0.0.1" or request.url.scheme != "http":
            raise HTTPException(400,"Open the local studio at http://127.0.0.1 before connecting.")
        with lock:
            if any(j["status"]=="running" for j in jobs.values()):
                raise HTTPException(409,"Finish the current run first.")
            try:
                if not channel.connected():
                    clear_owner_runs()
                url, state = channel.begin(request.url.port or 80)
            except (ValueError, OSError) as exc:
                raise HTTPException(400,str(exc)) from None
        response = JSONResponse({"url":url})
        response.set_cookie("sentio_oauth_state",state,max_age=600,httponly=True,
                            samesite="lax",path="/oauth/youtube/callback")
        return response

    @app.get("/oauth/youtube/callback")
    def channel_callback(request: Request, state: str="", code: str="", error: str=""):
        local_channel()
        outcome = "error"
        if not error:
            try:
                channel.finish(state,request.cookies.get("sentio_oauth_state",""),code)
                outcome = "connected"
            except (RuntimeError, ValueError, TypeError):
                pass
        response = RedirectResponse("/?channel="+outcome,status_code=303,
                                    headers={"Cache-Control":"no-store","Referrer-Policy":"no-referrer"})
        response.delete_cookie("sentio_oauth_state",path="/oauth/youtube/callback")
        return response

    @app.get("/api/channel/overview")
    def channel_overview(page: str=""):
        local_channel()
        if len(page)>500:
            raise HTTPException(400,"Invalid page token.")
        try:
            return channel.overview(page)
        except (RuntimeError,ValueError,KeyError):
            raise HTTPException(400,"Cannot load your channel. Check Google authorization and API access.") from None

    @app.post("/api/channel/disconnect")
    def channel_disconnect():
        local_channel()
        with lock:
            if any(j["status"]=="running" for j in jobs.values()):
                raise HTTPException(409,"Finish the current run before disconnecting.")
            try:
                clear_owner_runs()
            except OSError:
                raise HTTPException(500,"Could not remove temporary channel reports. Close other files and retry.") from None
            revoked=channel.disconnect()
        return {"disconnected":True,"revoked":revoked}

    @app.post("/api/pair")
    def connect(body:PairInput):
        nonlocal session_token
        if hosted_mode=="demo": raise HTTPException(403,"Pairing is disabled in public demo mode")
        try:
            base,token=pair(body.code,DEFAULT_BASE)
            # Verify the exact paired credential before advertising a connection.
            models_result=OllaBridge(base=base,key=token,timeout=20).models()
            models=[m["id"] for m in models_result.get("data",[]) if isinstance(m,dict) and isinstance(m.get("id"),str)]
            if not isolated_session:
                save_token(base,token)
            session_token=token
            return {"paired":True,"models":models}
        except (RuntimeError,ValueError,OSError) as exc:
            raise HTTPException(400,str(exc)) from None

    @app.post("/api/unpair")
    def disconnect_bridge():
        nonlocal session_token
        if not isolated_session:
            raise HTTPException(403,"Disconnect is available in personal sessions")
        with lock:
            if app.state.has_active_run():
                raise HTTPException(409,"Finish the current run first.")
            session_token=""
        return {"disconnected":True}

    @app.get("/api/models")
    def models():
        if hosted_mode=="demo": raise HTTPException(403,"Model discovery is disabled in public demo mode")
        token=cloud_key()
        if not token:
            raise HTTPException(400,"Connect OllaBridge first using a fresh pairing code.")
        try:
            return {"models":[m["id"] for m in OllaBridge(base=DEFAULT_BASE,key=token,timeout=20).models().get("data",[])]}
        except (RuntimeError,ValueError,KeyError):
            raise HTTPException(502,"Could not discover authorized OllaBridge models") from None

    @app.post("/api/runs",status_code=202)
    def start(body:RunInput):
        if hosted_mode=="private" and body.demo:
            raise HTTPException(403,"Synthetic research is not available in the private workspace")
        if hosted_mode=="demo":
            if not body.demo: raise HTTPException(403,"Public Space supports only the synthetic demo")
            body=RunInput(demo=True,use_ai=False,profile="employment",backend="lexical")
        if body.profile not in ("auto","employment","general") or body.backend not in ("lexical","semantic","cloud"):
            raise HTTPException(400,"Invalid research settings")
        cloud=None
        owner_client=None
        key=body.youtube_key or ("" if isolated_session else os.getenv("YOUTUBE_API_KEY",""))
        if isolated_session:
            if body.backend!="lexical":
                raise HTTPException(400,"Personal sessions currently support standard similarity analysis only.")
            body.max_comments=min(body.max_comments or 500,500)
        ai=body.use_ai and not body.demo
        if not body.demo:
            try: video_id(body.url.strip())
            except ValueError as exc: raise HTTPException(400,str(exc)) from None
            if not body.policy_reviewed: raise HTTPException(400,"Confirm applicable YouTube data permissions in Settings.")
            if body.owner_video:
                local_channel()
                if ai or body.backend!="lexical":
                    raise HTTPException(400,"My Channel currently supports local descriptive analysis only.")
                try:
                    owner_client=channel.owned_video(video_id(body.url.strip()))
                except (RuntimeError,ValueError,KeyError):
                    raise HTTPException(400,"Connect your channel and select one of your videos.") from None
                key=""
            elif not key: raise HTTPException(400,"Set a YouTube API key in Settings.")
            if body.backend=="cloud" and not ai: raise HTTPException(400,"Cloud embeddings require AI mode.")
            if ai:
                if not body.allow_model_processing: raise HTTPException(400,"Confirm permission for AI evidence processing.")
                cloud=OllaBridge(base=DEFAULT_BASE,model=body.model,key=cloud_key() or "")
                if not cloud.key: raise HTTPException(400,"Pair OllaBridge in Settings first.")
        with lock:
            if hosted_mode=="demo":
                for rid,j in jobs.items():
                    if j["status"] in ("running","complete"):
                        return {"id":rid}
                for p in root.iterdir():
                    if re.fullmatch(r"[a-f0-9]{32}",p.name) and not p.is_symlink():
                        try:
                            if json.loads((p/"studio.json").read_text()).get("demo"):
                                return {"id":p.name}
                        except (OSError,ValueError): pass
                if len(jobs)>=3: raise HTTPException(503,"Demo retry limit reached; restart the Space")
            if isolated_session and len(jobs)>=5:
                raise HTTPException(409,"This session has reached its five-run limit. Export your reports before signing out.")
            if hosted_mode=="private" and sum(p.is_dir() for p in root.iterdir())>=(5 if isolated_session else 50):
                raise HTTPException(409,"Workspace run limit reached; remove old results or restart the Space")
            if any(j["status"]=="running" for j in jobs.values()):
                raise HTTPException(409,"A research run is already active.")
            if owner_client is not None and (not channel.connected() or
                    not hmac.compare_digest(owner_client.access_token, channel.access_token())):
                raise HTTPException(403,"Channel connection changed or expired.")
            rid=uuid.uuid4().hex
            if owner_client is not None:
                owner_runs.add(rid)
            run_path=folder(rid)
            jobs[rid]={"status":"running","stage":"collect","detail":"Starting research","metrics":{}}
        def emit(event):
            with lock:
                j=jobs[rid]
                j.update(stage=event["stage"],detail=event["detail"])
                j["metrics"].update({k:v for k,v in event.items() if k not in ("stage","detail")})
        def worker():
            try:
                runner(run_path,url=body.url.strip(),youtube_key=key,demo=body.demo,profile=body.profile,
                       backend=body.backend,cloud=cloud,use_ai=ai,allow_model_processing=body.allow_model_processing,
                       policy_reviewed=body.policy_reviewed,max_comments=body.max_comments,progress=emit,
                       **({"client":owner_client} if owner_client is not None else {}))
                with lock: jobs[rid]["status"]="complete"
            except Exception:
                # Never expose credentials or traceback in the browser.
                with lock:
                    jobs[rid].update(status="error",detail="Research stopped. Check API quota, permissions, model availability and local dependencies.")
        threading.Thread(target=worker,daemon=True).start()
        return {"id":rid}

    @app.get("/api/runs/{run_id}")
    def status(run_id:str):
        folder(run_id)
        with lock:
            if run_id in jobs:
                return json.loads(json.dumps(jobs[run_id]))
        if (folder(run_id)/"studio.json").is_file():
            if hosted_mode in ("demo","private"): read_report(run_id)
            return {"status":"complete","stage":"report","detail":"Report saved","metrics":{}}
        raise HTTPException(404,"Run not found")

    @app.get("/api/runs/{run_id}/report")
    def report(run_id:str):
        return read_report(run_id)

    @app.get("/api/runs/{run_id}/download")
    def download(run_id:str,format:str="md"):
        read_report(run_id)
        if format not in ("md","json"): raise HTTPException(400,"Unsupported format")
        name="extended_report."+format
        return FileResponse(folder(run_id)/name,filename="sentiopilot-report."+format)

    @app.get("/api/history")
    def history():
        result=[]
        paths=list(root.iterdir())
        if owner_storage is not None and channel.connected():
            paths.extend(Path(owner_storage.name).iterdir())
        for p in sorted(paths,key=lambda x:x.stat().st_mtime,reverse=True):
            if not re.fullmatch(r"[a-f0-9]{32}",p.name) or p.is_symlink(): continue
            try:
                meta=json.loads((p/"studio.json").read_text())
                if (hosted_mode=="demo" and not meta.get("demo")) or (hosted_mode=="private" and meta.get("demo")): continue
                result.append({"id":p.name,"demo":meta["demo"],"video_id":meta["video_id"]})
            except (OSError,ValueError,KeyError): continue
            if len(result)>=30: break
        return result

    @app.get("/{path:path}")
    def frontend(path:str):
        if path.startswith("api/"): raise HTTPException(404,"Unknown endpoint")
        target=(static/path).resolve()
        if target.is_relative_to(static) and target.is_file(): return FileResponse(target)
        if (static/"index.html").is_file(): return FileResponse(static/"index.html")
        raise HTTPException(404,"Studio files are missing. Install a packaged release or run python scripts/install.py from the source checkout.")
    return app

def serve(open_browser=True, port=8765):
    """Serve locally and open the browser only after successful startup."""
    import uvicorn
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    static = resolve_static()
    if not (static / "index.html").is_file():
        message = ("Studio files are missing. Install a packaged release or run "
                   "python scripts/install.py from the source checkout.")
        if open_browser:
            raise RuntimeError(message)
        print(message + " Starting API only for development.", flush=True)
    url = f"http://127.0.0.1:{port}"
    print(f"SentioPilot Studio: {url}", flush=True)

    def launch_browser():
        try:
            webbrowser.open(url)
        except (OSError, webbrowser.Error):
            print(f"Open {url} in your browser.", flush=True)

    class StudioServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started and open_browser:
                threading.Thread(target=launch_browser, daemon=True).start()

    server = StudioServer(uvicorn.Config(create_app(static=static), host="127.0.0.1",
                                        port=port, access_log=False))
    server.run()
