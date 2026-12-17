"""Opt-in public beta: HF OAuth, bounded, isolated, temporary browser sessions."""
import asyncio
from contextlib import asynccontextmanager, suppress
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from fastapi import FastAPI, Request as Incoming
from fastapi.responses import JSONResponse, RedirectResponse, FileResponse
from .pairing import NoRedirect
from .studio_runner import run_studio
from .web_api import create_app, resolve_static

COOKIE = "sentio_session"
STATE = "sentio_oauth"
MAX_SESSIONS = 12
TTL = 3600

def provider_json(path, form=None, token=None):
    headers={"Accept":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    if form is not None:
        headers["Content-Type"]="application/x-www-form-urlencoded"
        secret=os.getenv("OAUTH_CLIENT_SECRET","")
        if secret:
            headers["Authorization"]="Basic "+base64.b64encode((form["client_id"]+":"+secret).encode()).decode()
    req=Request("https://huggingface.co/oauth/"+path,
                data=urlencode(form).encode() if form is not None else None,headers=headers)
    with build_opener(NoRedirect()).open(req,timeout=15) as result:
        return json.load(result)

def create_public_app(static=None, runner=run_studio, *, secure_cookie=True):
    """Only session-owned sub-apps receive protected API requests.

    No owner environment credentials, local pairing files, or previous private
    result directory are used. Sessions are intentionally not durable accounts.
    """
    static=Path(static or resolve_static()).resolve()
    client_id=os.getenv("OAUTH_CLIENT_ID","").strip()
    host=os.getenv("SPACE_HOST","").strip().lower()
    configured=bool(client_id and re.fullmatch(r"[a-z0-9-]+\.hf\.space",host))
    origin="https://"+host
    redirect=origin+"/auth/callback"
    lock=threading.RLock()
    pending={}
    sessions={}
    workers=threading.BoundedSemaphore(2)

    def limited_runner(*args,**kwargs):
        if not workers.acquire(blocking=False):
            raise RuntimeError("Server busy")
        try: return runner(*args,**kwargs)
        finally: workers.release()

    def cleanup():
        now=time.monotonic()
        for state,item in list(pending.items()):
            if item[1]<=now: pending.pop(state,None)
        for sid,item in list(sessions.items()):
            if item["expires"]<=now and not item["active"] and not item["app"].state.has_active_run():
                sessions.pop(sid)
                item["temp"].cleanup()

    @asynccontextmanager
    async def lifespan(_app):
        async def reap():
            while True:
                await asyncio.sleep(30)
                with lock: cleanup()
        task=asyncio.create_task(reap())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError): await task

    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)

    def current(request):
        item=sessions.get(request.cookies.get(COOKIE,""))
        return item if item and item["expires"]>time.monotonic() else None

    def reply(data,status=200):
        return JSONResponse(data,status_code=status,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"})

    class SessionDispatcher:
        def __init__(self, inner): self.inner=inner
        async def __call__(self,scope,receive,send):
            if scope["type"]!="http" or not scope["path"].startswith("/api/"):
                async def safe_send(message):
                    if message["type"]=="http.response.start":
                        message["headers"]=list(message.get("headers",[]))+[(b"referrer-policy",b"no-referrer"),(b"x-content-type-options",b"nosniff")]
                        if scope.get("path","").startswith("/auth/"):
                            message["headers"].append((b"cache-control",b"no-store"))
                    await send(message)
                return await self.inner(scope,receive,safe_send)
            request=Incoming(scope,receive)
            path=scope["path"]
            if request.headers.get("sec-fetch-site")=="cross-site":
                return await reply({"detail":"Cross-site requests denied"},403)(scope,receive,send)
            if request.method not in ("GET","HEAD") and (request.headers.get("x-sentiopilot")!="local" or request.headers.get("origin",origin)!=origin):
                return await reply({"detail":"Invalid request origin"},403)(scope,receive,send)
            response=None
            with lock:
                cleanup()
                item=current(request)
                if path=="/api/bootstrap":
                    response=reply({"mode":"private","requires_access_key":False,"public_accounts":True,
                                    "signed_in":bool(item),"username":item["name"] if item else "",
                                    "login_available":configured})
                elif not item:
                    response=reply({"detail":"Sign in with Hugging Face to start research."},401)
                elif path=="/api/logout" and request.method=="POST":
                    item["expires"]=0
                    cleanup()
                    response=reply({"signed_out":True})
                    response.delete_cookie(COOKIE,path="/",secure=secure_cookie,httponly=True,samesite="lax")
                elif path in ("/api/pair","/api/models","/api/runs") and (path!="/api/runs" or request.method=="POST"):
                    now=time.monotonic()
                    calls=item["calls"]
                    calls[:]=[t for t in calls if now-t<60]
                    if len(calls)>=8:
                        response=reply({"detail":"Too many requests. Try again in a minute."},429)
                    else:
                        calls.append(now)
                        item["active"]+=1
                else:
                    item["active"]+=1
            if response is not None:
                return await response(scope,receive,send)
            try:
                await item["app"](scope,receive,send)
            finally:
                with lock:
                    item["active"]-=1
                    cleanup()

    @app.get("/auth/login")
    def login(request:Incoming):
        if not configured: return reply({"detail":"Hugging Face sign-in is not configured."},503)
        state=secrets.token_urlsafe(32)
        verifier=secrets.token_urlsafe(64)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        with lock:
            cleanup()
            if len(pending)>=64: return reply({"detail":"Too many sign-in requests. Try again shortly."},429)
            pending[state]=(verifier,time.monotonic()+300)
        query=urlencode({"client_id":client_id,"redirect_uri":redirect,"response_type":"code","scope":"openid profile","state":state,"code_challenge":challenge,"code_challenge_method":"S256"})
        response=RedirectResponse("https://huggingface.co/oauth/authorize?"+query)
        response.set_cookie(STATE,state,max_age=300,httponly=True,secure=secure_cookie,samesite="lax",path="/auth/callback")
        return response

    @app.get("/auth/callback")
    def callback(request:Incoming,state:str="",code:str=""):
        cookie=request.cookies.get(STATE,"")
        with lock:
            entry=pending.pop(state,None) if cookie and hmac.compare_digest(state,cookie) else None
        if not configured or not entry or entry[1]<=time.monotonic() or not code:
            return RedirectResponse("/?login=failed",status_code=303)
        try:
            result=provider_json("token",{"client_id":client_id,"code":code,"grant_type":"authorization_code","redirect_uri":redirect,"code_verifier":entry[0]})
            user=provider_json("userinfo",token=result["access_token"])
            if not isinstance(user.get("sub"),str) or not user["sub"]: raise ValueError("Missing subject")
            name=str(user.get("preferred_username") or "Researcher")[:100]
        except Exception:
            return RedirectResponse("/?login=failed",status_code=303)
        with lock:
            cleanup()
            previous=current(request)
            if previous: previous["expires"]=0
            cleanup()
            if len(sessions)>=MAX_SESSIONS:
                return RedirectResponse("/?login=busy",status_code=303)
            temp=tempfile.TemporaryDirectory(prefix="sentio-user-")
            sid=secrets.token_urlsafe(32)
            sessions[sid]={"name":name,"expires":time.monotonic()+TTL,"active":0,"calls":[],"temp":temp,
                           "app":create_app(root=temp.name,static=static,runner=limited_runner,
                                            hosted_mode="private",trusted_private_proxy=True,isolated_session=True)}
        response=RedirectResponse("/",status_code=303)
        response.delete_cookie(STATE,path="/auth/callback",secure=secure_cookie,httponly=True,samesite="lax")
        response.set_cookie(COOKIE,sid,max_age=TTL,secure=secure_cookie,httponly=True,samesite="lax",path="/")
        return response

    @app.get("/{path:path}")
    def frontend(path:str):
        target=(static/path).resolve()
        if target.is_relative_to(static) and target.is_file(): return FileResponse(target)
        if (static/"index.html").is_file(): return FileResponse(static/"index.html")
        return reply({"detail":"Studio assets unavailable"},503)
    return SessionDispatcher(app)
