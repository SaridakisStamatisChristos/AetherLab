import argparse
import importlib.metadata
import io
import json
import platform
import sqlite3
import sys
import zipfile
from .workspace import Workspace, uid, now
from .contracts import ScientificMetadata
from .canonical import canonical

def doctor():
    dependencies={}
    for name in ("pydantic","numpy","scipy","pyarrow","matplotlib","pillow"):
        try: dependencies[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: dependencies[name]=None
    with sqlite3.connect(":memory:") as db:
        try: db.execute("CREATE VIRTUAL TABLE probe USING fts5(body)"); fts=True
        except sqlite3.OperationalError: fts=False
    return dict(python=platform.python_version(),platform=platform.platform(),dependencies=dependencies,
                supported_python=sys.version_info[:2] in ((3,11),(3,12)),fts5=fts,network_required=False,
                external_adapters=False,schemas=["opaque/v1","scalar/v1","table/v1","array/v1","artifact-ref/v1","research-run/v1","project-exchange/v1"],worker_limits={"concurrent":1,"timeout_seconds":60,"native_threads":1})

def main(argv=None):
    if sys.version_info[:2] not in ((3,11),(3,12)):
        print(json.dumps({"error":"unsupported_python","detail":"Use CPython 3.11 or 3.12"}),file=sys.stderr);return 2
    p=argparse.ArgumentParser(prog="aetherlab")
    p.add_argument("--workspace",default="research-lab")
    p.add_argument("--json",action="store_true")
    sp=p.add_subparsers(dest="command",required=True)
    sp.add_parser("doctor")
    ws=sp.add_parser("workspace").add_subparsers(dest="action",required=True)
    ws.add_parser("init");ws.add_parser("recovery");q=ws.add_parser("gc");q.add_argument("--confirm",action="store_true")
    pr=sp.add_parser("project").add_subparsers(dest="action",required=True)
    pr.add_parser("list")
    q=pr.add_parser("new");q.add_argument("--title",required=True)
    q=pr.add_parser("show");q.add_argument("id")
    q=pr.add_parser("edit");q.add_argument("id");q.add_argument("--expected",required=True);q.add_argument("--title",required=True);q.add_argument("--archive",action="store_true")
    q=sp.add_parser("import");q.add_argument("project");q.add_argument("path");q.add_argument("--schema",default="opaque/v1");q.add_argument("--format",default="opaque");q.add_argument("--unit")
    ar=sp.add_parser("artifact").add_subparsers(dest="action",required=True)
    for name in ("inspect","verify"):
        q=ar.add_parser(name);q.add_argument("project");q.add_argument("id")
    q=sp.add_parser("protocol");q.add_argument("project");q.add_argument("--expected",required=True);q.add_argument("--question",required=True);q.add_argument("--freeze",action="store_true")
    q=sp.add_parser("diagnostic");q.add_argument("project")
    from .commands import add_commands, execute, standalone
    add_commands(sp)
    args=list(sys.argv[1:] if argv is None else argv)
    if "--json" in args: args.remove("--json");args.insert(0,"--json")
    if "--workspace" in args:
        i=args.index("--workspace")
        if i+1<len(args):args=["--workspace",args[i+1]]+args[:i]+args[i+2:]
    a=p.parse_args(args)
    try:
        if a.command=="doctor": result=doctor()
        elif (standalone_result:=standalone(a)) is not None: result=standalone_result
        else:
            with Workspace.open(a.workspace) as lab:
                if a.command=="workspace": result={"initialized":True} if a.action=="init" else lab.gc(a.confirm) if a.action=="gc" else lab.recovery()
                elif a.command=="project":
                    if a.action=="new": result=lab.create_project(a.title)
                    elif a.action=="show": result=lab.project(a.id)
                    elif a.action=="edit": result=lab.edit_project(a.id,a.expected,a.title,a.archive)
                    else: result=[x.model_dump(mode="json") for x in lab.list_projects()]
                elif a.command=="import": result=lab.import_file(a.project,a.path,a.schema,a.format,ScientificMetadata(unit=a.unit))
                elif a.command=="artifact":
                    art=lab.artifact(a.project,a.id)
                    result=art if a.action=="inspect" else lab.verify_artifact(art.ref)
                elif a.command=="protocol": result=lab.save_protocol(a.project,a.expected,a.question,frozen=a.freeze)
                elif a.command=="diagnostic":
                    body=canonical({"schema":"scalar/v1","value":sum([1,2,3]),"unit":None,"method":"integer_sum","scientific_claim":False})
                    art=lab.import_stream(a.project,io.BytesIO(body),"diagnostic.json","scalar/v1","json")
                    id=uid(); result={"id":id,"activity":"diagnostic","status":"completed","evidence":"observed","output":art.id,"created_at":now()}
                    lab.put_record(a.project,"diagnostic",id,result)
                else: result=execute(lab,a)
        if hasattr(result,"model_dump"):
            record=result
            result=record.model_dump(mode="json")
            if hasattr(record,"id"):result["id"]=record.id
        print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        return 2 if isinstance(result,dict) and (result.get("integrity") in ("missing","corrupt") or result.get("status") in ("failed","invalid","integrity_error","unsupported","cancelled","interrupted","blocked","incomplete","corrupt","corrupt_or_unsupported")) else 0
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,zipfile.BadZipFile) as exc:
        print(json.dumps({"error":type(exc).__name__,"detail":str(exc)}),file=sys.stderr)
        return 2

if __name__=="__main__": raise SystemExit(main())
