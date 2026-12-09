"""Command-line equivalents of the shared service, plus explicit local file actions."""
from pathlib import Path
from .canonical import loads
from .service import Service
from . import bundles, recovery, capabilities, activities

def _payload(path):
    with Path(path).open("rb") as f:return loads(f.read(2*1024**2+1))

def add_commands(sp):
    p=sp.add_parser("call",help="Call a named shared service operation with a JSON argument file")
    p.add_argument("operation");p.add_argument("args_file")
    p=sp.add_parser("search");p.add_argument("project");p.add_argument("query",nargs="?",default="");p.add_argument("--tag");p.add_argument("--kind");p.add_argument("--after",default="");p.add_argument("--limit",type=int,default=50);p.add_argument("--license");p.add_argument("--status",choices=["present_unchecked","missing"]);p.add_argument("--imported-from");p.add_argument("--imported-to");p.add_argument("--snapshot",type=int)
    p=sp.add_parser("preview");p.add_argument("project");p.add_argument("id");p.add_argument("--limit",type=int,default=100);p.add_argument("--table-spec")
    p=sp.add_parser("activity").add_subparsers(dest="action",required=True)
    p.add_parser("list")
    q=p.add_parser("run");q.add_argument("project");q.add_argument("operation");q.add_argument("parameters");q.add_argument("--input",action="append",default=[]);q.add_argument("--approve",action="store_true");q.add_argument("--timeout",type=float,default=60)
    q=p.add_parser("rerun");q.add_argument("project");q.add_argument("id");q.add_argument("--approve",action="store_true")
    p=sp.add_parser("compare");p.add_argument("project");p.add_argument("candidate");p.add_argument("reference");p.add_argument("--atol",type=float,default=1e-12);p.add_argument("--rtol",type=float,default=1e-10)
    p=sp.add_parser("claim").add_subparsers(dest="action",required=True)
    q=p.add_parser("add");q.add_argument("project");q.add_argument("record")
    q=p.add_parser("review");q.add_argument("project");q.add_argument("id");q.add_argument("--expected",required=True);q.add_argument("--reviewer",required=True);q.add_argument("--note",required=True)
    p=sp.add_parser("capability").add_subparsers(dest="action",required=True)
    q=p.add_parser("register");q.add_argument("project");q.add_argument("descriptor")
    q=p.add_parser("discover");q.add_argument("project");q.add_argument("directory")
    q=p.add_parser("list");q.add_argument("project");q.add_argument("--discovery")
    p=sp.add_parser("report");p.add_argument("project");p.add_argument("--title",required=True);p.add_argument("sections")
    p=sp.add_parser("bundle").add_subparsers(dest="action",required=True)
    q=p.add_parser("export");q.add_argument("project");q.add_argument("path")
    q=p.add_parser("verify");q.add_argument("path")
    q=p.add_parser("import");q.add_argument("path")
    p=sp.add_parser("backup");p.add_argument("path")
    p=sp.add_parser("restore");p.add_argument("path");p.add_argument("destination")
    p=sp.add_parser("gallery").add_subparsers(dest="action",required=True)
    p.add_parser("list")
    q=p.add_parser("load");q.add_argument("id")
    q=p.add_parser("exercise");q.add_argument("id");q.add_argument("--approve",action="store_true")
    p=sp.add_parser("export",help="Export exact artifact bytes or a canonical neutral manifest")
    p.add_argument("project");p.add_argument("kind",choices=["original","artifact","run","claim","project"]);p.add_argument("id");p.add_argument("path")
    p=sp.add_parser("serve");p.add_argument("--port",type=int,default=0)

def standalone(a):
    if a.command=="bundle" and a.action=="verify":return bundles.verify(a.path)
    if a.command=="restore":return {"restored":recovery.restore(a.path,a.destination)}
    if a.command=="activity" and a.action=="list":return activities.REGISTRY
    if a.command=="gallery" and a.action=="list":
        from .gallery import definitions
        return definitions()
    return None

def execute(lab,a):
    s=Service(lab)
    if a.command=="call":return s.dispatch(a.operation,_payload(a.args_file))
    if a.command=="search":return s.dispatch("search",dict(project=a.project,query=a.query,tag=a.tag,kind=a.kind,after=a.after,limit=a.limit,license=a.license,status=a.status,imported_from=a.imported_from,imported_to=a.imported_to,snapshot=a.snapshot))
    if a.command=="preview":
        return s.dispatch("preview",dict(project=a.project,id=a.id,limit=a.limit,table_spec=_payload(a.table_spec) if a.table_spec else None))
    if a.command=="activity":
        if a.action=="run":return s.dispatch("activity_run",dict(project=a.project,operation=a.operation,parameters=_payload(a.parameters),inputs=a.input,approved=a.approve,timeout=a.timeout))
        return s.dispatch("activity_rerun",dict(project=a.project,id=a.id,approved=a.approve))
    if a.command=="compare":return s.dispatch("compare",dict(project=a.project,candidate=a.candidate,reference=a.reference,policy=dict(atol=a.atol,rtol=a.rtol)))
    if a.command=="claim":
        if a.action=="add":return s.dispatch("claim",dict(project=a.project,claim=_payload(a.record)))
        return s.dispatch("review",dict(project=a.project,id=a.id,expected_revision=a.expected,reviewer=a.reviewer,note=a.note))
    if a.command=="capability":
        if a.action=="register":
            with Path(a.descriptor).open("rb") as f:data=f.read(2*1024**2+1)
            return capabilities.register(lab,a.project,data,Path(a.descriptor).name)
        if a.action=="discover":return capabilities.discover(lab,a.project,a.directory)
        return s.dispatch("capabilities",dict(project=a.project,discovery=a.discovery))
    if a.command=="report":return s.dispatch("report",dict(project=a.project,title=a.title,sections=_payload(a.sections)))
    if a.command=="bundle":
        if a.action=="export":return bundles.export(lab,a.project,a.path)
        if a.action=="import":return bundles.import_bundle(lab,a.path)
    if a.command=="backup":return recovery.backup(lab,a.path)
    if a.command=="gallery":
        from .gallery import load,exercise
        return load(lab,a.id) if a.action=="load" else exercise(lab,a.id,a.approve)
    if a.command=="export":
        from .exchange import export_file
        return export_file(lab,a.project,a.kind,a.id,a.path)
    if a.command=="serve":
        from .workbench import serve
        serve(lab,a.port);return {"stopped":True}
    raise ValueError("unsupported command")
