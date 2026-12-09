"""Loopback-only local workstation. Serialized workspace access, explicit run/cancel."""
import hmac
import io
import json
import secrets
import socket
import tempfile
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from .canonical import loads,canonical,MAX_JSON
from .contracts import ScientificMetadata
from .service import Service
from .workspace import uid
from . import bundles,recovery,activities

def _safe(v):
    if type(v) is int and abs(v)>2**53-1:return {"exact_integer":str(v)}
    if isinstance(v,list):return [_safe(x) for x in v]
    if isinstance(v,dict):return {k:_safe(x) for k,x in v.items()}
    return v

class BoundedReader:
    def __init__(self,stream,n):self.stream=stream;self.remaining=n
    def read(self,n):
        if self.remaining==0:return b""
        data=self.stream.read(min(n,self.remaining))
        if not data:raise ValueError("incomplete upload")
        self.remaining-=len(data);return data

class Workbench(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,lab,port=0):
        self.lab=lab;self.service=Service(lab);self.token=secrets.token_urlsafe(32)
        self.guard=threading.Lock();self.jobs_lock=threading.Lock();self.jobs={};self.worker=None
        self.slots=threading.BoundedSemaphore(8)
        super().__init__(("127.0.0.1",port),Handler)
        self.authority="127.0.0.1:"+str(self.server_port);self.origin="http://"+self.authority
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            request.close();return
        try:super().process_request(request,address)
        except BaseException:self.slots.release();raise
    def process_request_thread(self,request,address):
        try:super().process_request_thread(request,address)
        finally:self.slots.release()
    def start_job(self,args):
        if args.get("approved") is not True:raise ValueError("explicit approval required")
        with self.jobs_lock:
            if self.worker and self.worker.is_alive():raise ValueError("one reference worker already running")
            if len(self.jobs)>=1000:raise ValueError("session job limit")
            id=uid();event=threading.Event();job={"id":id,"status":"running","cancel":event}
            self.jobs[id]=job
            def work():
                try:
                    with self.guard:
                        project=args["project"]
                        params={k:v for k,v in args.items() if k!="project"}
                        if "rerun_id" in params:
                            if set(params)!={"rerun_id","approved"}:raise ValueError("unexpected rerun parameters")
                            result=activities.rerun(self.lab,project,params["rerun_id"],approved=True,cancel=event.is_set)
                        else:result=activities.run(self.lab,project,**params,cancel=event.is_set)
                    data={"status":result.status,"result":result.model_dump(mode="json")}
                except Exception as exc:data={"status":"failed","error":str(exc)}
                with self.jobs_lock:job.update(data)
            self.worker=threading.Thread(target=work,daemon=False);self.worker.start()
        return {"id":id,"status":"running"}
    def job(self,id,cancel=False):
        with self.jobs_lock:
            if id not in self.jobs:raise KeyError("job not found")
            job=self.jobs[id]
            if cancel and job["status"]=="running":job["cancel"].set()
            return {k:v for k,v in job.items() if k!="cancel"}
    def close_jobs(self):
        with self.jobs_lock:
            for j in self.jobs.values():j["cancel"].set()
        if self.worker:self.worker.join()

class Handler(BaseHTTPRequestHandler):
    server_version="AetherLab/0.1"
    sys_version=""
    def setup(self):
        super().setup();self.connection.settimeout(15)
    def log_message(self,*args):pass
    def _send(self,status,body,mime="application/json",download=None):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if download:self.send_header("Content-Disposition",'attachment; filename="'+download+'"')
        self.end_headers();self.wfile.write(body)
    def _json(self,status,data):
        self._send(status,json.dumps(_safe(data),ensure_ascii=True,allow_nan=False).encode())
    def _check(self,api=False,mutation=False):
        if self.headers.get_all("Host")!=[self.server.authority]:raise PermissionError("foreign Host")
        if len(self.path)>4096:raise ValueError("request path limit")
        origin=self.headers.get("Origin")
        if (mutation and origin!=self.server.origin) or (origin is not None and origin!=self.server.origin):raise PermissionError("foreign or missing Origin")
        if api:
            token=self.headers.get("X-AetherLab-Token","")
            if not hmac.compare_digest(token,self.server.token):raise PermissionError("invalid session token")
    def _body(self,limit):
        if self.headers.get("Transfer-Encoding") is not None:raise ValueError("chunked request unsupported")
        lengths=self.headers.get_all("Content-Length")
        if not lengths or len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdigit():raise ValueError("Content-Length required")
        n=int(lengths[0])
        if n>limit:raise ValueError("request too large")
        return BoundedReader(self.rfile,n)
    def _args(self):
        reader=self._body(MAX_JSON)
        return loads(reader.read(reader.remaining))
    def _locked(self,fn):
        if not self.server.guard.acquire(blocking=False):raise BlockingIOError("reference activity active; retry after completion")
        try:return fn()
        finally:self.server.guard.release()
    def _errors(self,fn):
        try:fn()
        except PermissionError as exc:self._json(403,{"error":str(exc)})
        except BlockingIOError as exc:self._json(409,{"error":str(exc)})
        except (ValueError,TypeError,KeyError,OSError) as exc:self._json(400,{"error":str(exc),"category":type(exc).__name__})
        except Exception as exc:self._json(500,{"error":type(exc).__name__})
    def do_GET(self):self._errors(self._get)
    def do_POST(self):self._errors(self._post)
    def _get(self):
        u=urlsplit(self.path);q=parse_qs(u.query)
        if u.path in ("/","/app.js","/style.css"):
            self._check()
            name={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[u.path]
            data=files("aetherlab").joinpath("static",name).read_bytes()
            if name=="index.html":data=data.replace(b"__SESSION_TOKEN__",self.server.token.encode("ascii"))
            self._send(200,data,{"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8"}[name]);return
        self._check(api=True)
        if u.path=="/api/job":self._json(200,self.server.job(q["id"][0]));return
        if u.path=="/api/manifest":
            from .exchange import payload
            kind=q["kind"][0]
            if kind not in ("artifact","run","claim","project"):raise ValueError("unknown manifest kind")
            data=self._locked(lambda:payload(self.server.lab,q["project"][0],kind,q.get("id",[None])[0]))
            self._send(200,data,"application/json",kind+"-manifest.json");return
        if u.path=="/api/download":
            project=q["project"][0];id=q["id"][0]
            data=self._locked(lambda:self.server.lab.read_artifact(project,id))
            self._send(200,data,"application/octet-stream",id+".bin");return
        self._json(404,{"error":"unknown path"})
    def _post(self):
        self._check(api=True,mutation=True)
        u=urlsplit(self.path);q=parse_qs(u.query);lab=self.server.lab
        if u.path=="/api/call":
            body=self._args()
            if set(body)!={"operation","args"}:raise ValueError("invalid call")
            op=body["operation"];args=body["args"]
            if op in ("activity_run","activity_rerun"):raise ValueError("use explicit reference job endpoint")
            result=self._locked(lambda:self.server.service.dispatch(op,args))
            self._json(200,result);return
        if u.path=="/api/job":
            self._json(202,self.server.start_job(self._args()));return
        if u.path=="/api/cancel":
            self._json(200,self.server.job(self._args()["id"],cancel=True));return
        if u.path=="/api/manifest":
            reader=self._body(MAX_JSON);data=reader.read(reader.remaining)
            project=q["project"][0];kind=q["kind"][0]
            if kind=="run":
                from .research import import_run
                result=self._locked(lambda:import_run(lab,project,data))
            elif kind=="descriptor":
                from .capabilities import register
                result=self._locked(lambda:register(lab,project,data))
            else:raise ValueError("unknown manifest kind")
            self._json(200,result);return
        if u.path=="/api/upload":
            stream=self._body(lab.limits.artifact_bytes)
            def upload():
                meta=ScientificMetadata(title=q["name"][0])
                return lab.import_stream(q["project"][0],stream,q["name"][0],q.get("schema",["opaque/v1"])[0],q.get("format",["opaque"])[0],meta)
            a=self._locked(upload);self._json(200,{"id":a.id,**a.model_dump(mode="json")});return
        if u.path=="/api/bundle":
            action=q["action"][0]
            if action in ("verify","import"):
                stream=self._body(bundles.MAX_TOTAL+4*1024**2)
                with tempfile.TemporaryDirectory() as td:
                    path=Path(td)/"input.zip"
                    with path.open("wb") as f:
                        while chunk:=stream.read(1024*1024):f.write(chunk)
                    if action=="verify":result=bundles.verify(path)
                    else:result=self._locked(lambda:bundles.import_bundle(lab,path)).model_dump(mode="json")
                self._json(200,result);return
            if action=="export":
                args=self._args()
                with tempfile.TemporaryDirectory() as td:
                    path=Path(td)/"project.zip"
                    self._locked(lambda:bundles.export(lab,args["project"],path))
                    self._send(200,path.read_bytes(),"application/zip","aetherlab-project.zip")
                return
        self._json(404,{"error":"unknown path"})

def serve(lab,port=0):
    import sys
    for p in lab.list_projects():activities.reconcile_interrupted(lab,p.id)
    server=Workbench(lab,port)
    print("AetherLab: "+server.origin,file=sys.stderr,flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.close_jobs();server.server_close()
