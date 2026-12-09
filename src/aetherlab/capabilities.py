"""Inert descriptor catalog. No execution, fetch, or adapter activation."""
from pathlib import Path
import io
from .canonical import loads, digest, canonical
from .contracts import CapabilityDescriptor
from .workspace import uid, now

SUPPORTED={"opaque/v1","scalar/v1","table/v1","array/v1","research-run/v1","artifact-ref/v1","project-exchange/v1","reference-result/v1"}

def register(lab,project,data,source="manual"):
    if not isinstance(data,bytes):raise ValueError("descriptor bytes required")
    descriptor=CapabilityDescriptor.model_validate(loads(data))
    id=digest(canonical([descriptor.namespace,descriptor.id,descriptor.version,digest(data)]))
    record={"id":id,"descriptor":descriptor.model_dump(mode="json"),"digest":digest(data)}
    with lab.transaction():
        art=lab.import_stream(project,io.BytesIO(data),"descriptor.json","capability-descriptor/v1","json")
        record["source_artifact"]=art.id
        lab._put(project,"capability",id,record)
        receipt=uid();lab._put(project,"capability_receipt",receipt,{"id":receipt,"capability":id,"source":source,"at":now(),"present":True})
    return record

def discover(lab,project,directory):
    root=Path(directory)
    if root.is_symlink() or not root.is_dir():raise ValueError("explicit local directory required")
    for p in root.absolute().parents:
        if p.is_symlink():raise ValueError("symlink discovery root")
    entries=[]
    for p in root.iterdir():
        if p.suffix.lower()==".json" and p.is_file() and not p.is_symlink():
            entries.append(p)
            if len(entries)>1000:raise ValueError("descriptor count limit")
    results=[];errors=[];seen=[]
    for p in sorted(entries):
        try:
            with p.open("rb") as f:data=f.read(2*1024**2+1)
            rec=register(lab,project,data,"directory:"+p.name)
            seen.append(rec["id"]);results.append(rec)
        except (ValueError,OSError) as exc:errors.append({"source":p.name,"error":str(exc)})
    id=uid()
    lab.put_record(project,"discovery",id,{"id":id,"at":now(),"seen":seen,"errors":errors})
    return {"found":results,"errors":errors,"discovery":id}

def catalog(lab,project,discovery=None):
    records=lab.records(project,"capability")
    groups={}
    for rec in records:
        d=rec["descriptor"];groups.setdefault((d["namespace"],d["id"],d["version"]),[]).append(rec)
    seen=set(lab.record(project,"discovery",discovery)["seen"]) if discovery else None
    result=[]
    for group in groups.values():
        for rec in group:
            d=rec["descriptor"]
            schemas=set(d["input_schemas"]+d["output_schemas"])
            compatible=bool(schemas) and schemas<=SUPPORTED
            state="conflict" if len(group)>1 else "unavailable" if seen is not None and rec["id"] not in seen else "compatible_exchange" if compatible else "present" if seen is not None and rec["id"] in seen else "declared"
            result.append({**rec,"state":state,"compatible_schemas":sorted(schemas&SUPPORTED),"verified_adapter":False,"runnable":False})
    return sorted(result,key=lambda r:r["id"])
