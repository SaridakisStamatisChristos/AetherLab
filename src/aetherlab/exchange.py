"""Documented inert neutral manifests, canonical bytes, explicit file export."""
import os
from pathlib import Path
from .canonical import canonical,digest,loads
from .contracts import ActivityRun

def manifest(lab,project,kind,id=None):
    lab.project(project)
    if kind=="artifact":
        a=lab.artifact(project,id)
        return {"schema":"artifact-ref/v1","id":a.id,"artifact":a.model_dump(mode="json"),"integrity":lab.verify_artifact(a.ref).integrity,
                "receipts":[loads(r[0]) for r in lab.db.execute("SELECT body FROM receipts WHERE project=? AND artifact=? ORDER BY id",(project,id))],"scientific_validity":"not_assessed"}
    if kind=="run":
        r=ActivityRun.model_validate(lab.record(project,"run",id))
        body=r.model_dump(mode="json")
        if r.evidence=="observed" and r.origin=="local":body["origin"]="aetherlab:"+project
        return {"schema":"research-run/v1",**body}
    if kind=="claim":
        from .research import protocol,claim_findings,claim_status
        c=lab.record(project,"claim",id)
        return {"schema":"claim/v1","claim":c,"protocol":protocol(lab,project,c["protocol"]).model_dump(mode="json"),"status":claim_status(lab,project,id),
                "findings":claim_findings(lab,project,id),"reviews":[r for r in lab.records(project,"review") if r["claim"]==id],"scientific_validity":"not_assessed"}
    if kind=="project":
        from .bundles import snapshot
        return snapshot(lab,project)
    raise ValueError("unsupported manifest kind")

def payload(lab,project,kind,id=None):
    if kind=="original":return lab.read_artifact(project,id)
    return canonical(manifest(lab,project,kind,id),max_bytes=64*1024**2 if kind=="project" else 2*1024**2)

def export_file(lab,project,kind,id,path):
    data=payload(lab,project,kind,id)
    destination=Path(path)
    created=False
    try:
        with destination.open("xb") as f:
            created=True;f.write(data);f.flush();os.fsync(f.fileno())
    except BaseException:
        if created:destination.unlink(missing_ok=True)
        raise
    return {"path":str(destination),"bytes":len(data),"sha256":digest(data),"kind":kind}
