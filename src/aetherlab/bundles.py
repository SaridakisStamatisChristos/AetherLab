"""Neutral portable projects and hash-verified inert archives."""
import hashlib
import io
import os
import re
import shutil
import stat
import struct
import tempfile
import zipfile
from pathlib import Path
from .canonical import canonical, loads, digest
from .contracts import ArtifactVersion, ProjectRevision, ProtocolRevision, ImportReceipt, ProvenanceEdge, ActivityRun, Claim
from .workspace import uid, now, Workspace, serialized

MAX_TOTAL=512*1024**2
MAX_ENTRIES=1000
MAX_MEMBER=64*1024**2
ALLOWED_NAME=re.compile(r"^(manifest\.json|project\.json|catalog\.sqlite|settings\.json|blobs/[0-9a-f]{64})$")

class ArchiveIncomplete(ValueError):pass
class ArchiveUnsupported(ValueError):pass

def _hash_file(path):
    h=hashlib.sha256();n=0
    with Path(path).open("rb") as f:
        while chunk:=f.read(1024*1024):
            h.update(chunk);n+=len(chunk)
            if n>MAX_MEMBER:raise ValueError("archive member limit")
    return {"sha256":h.hexdigest(),"size":n}

def _write_archive(destination,kind,paths):
    destination=Path(destination)
    if destination.exists():raise ValueError("refusing overwrite")
    if len(paths)+1>MAX_ENTRIES:raise ValueError("archive entry limit")
    files={name:_hash_file(path) for name,path in sorted(paths.items())}
    if sum(f["size"] for f in files.values())>MAX_TOTAL or any(f["size"]>MAX_MEMBER for f in files.values()):raise ValueError("archive size limit")
    manifest={"schema":kind,"files":files,"complete":True}
    fd,tmp=tempfile.mkstemp(dir=destination.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_STORED) as z:
            for name in sorted(paths):
                info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.external_attr=0o100600<<16
                with z.open(info,"w") as out,Path(paths[name]).open("rb") as src:shutil.copyfileobj(src,out,1024*1024)
            info=zipfile.ZipInfo("manifest.json",(1980,1,1,0,0,0));info.external_attr=0o100600<<16
            z.writestr(info,canonical(manifest))
        # Verify actual archive bytes before publication.
        with tempfile.TemporaryDirectory() as td:_read_archive(tmp,Path(td),kind)
        if destination.exists():raise ValueError("refusing overwrite")
        os.replace(tmp,destination)
    finally:Path(tmp).unlink(missing_ok=True)
    return manifest

def _read_archive(source,stage,expected=None):
    source=Path(source)
    if source.stat().st_size>MAX_TOTAL+4*1024**2:raise ValueError("archive input limit")
    # Reject ZIP64/multi-disk and huge entry counts before ZipFile allocates central directory.
    with source.open("rb") as f:
        f.seek(max(0,source.stat().st_size-65557))
        tail=f.read()
    off=tail.rfind(b"PK\x05\x06")
    if off<0 or len(tail)-off<22:raise ValueError("invalid ZIP footer")
    disk,cd_disk,n_disk,n_total,cd_size,cd_offset,comment=struct.unpack_from("<HHHHIIH",tail,off+4)
    if disk or cd_disk or n_disk!=n_total or n_total>MAX_ENTRIES or cd_size>2*1024**2 or off+22+comment!=len(tail):raise ValueError("ZIP bounds")
    with zipfile.ZipFile(source) as z:
        infos=z.infolist();names=set();total=0
        if len(infos)!=n_total:raise ValueError("ZIP count mismatch")
        for info in infos:
            name=info.filename
            mode=info.external_attr>>16
            if name in names or not ALLOWED_NAME.fullmatch(name) or info.orig_filename!=name or stat.S_IFMT(mode) not in (0,stat.S_IFREG) or info.is_dir() or info.flag_bits&1:
                raise ValueError("unsafe or duplicate archive member")
            if info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ArchiveUnsupported("unsupported ZIP compression")
            names.add(name);total+=info.file_size
            if info.file_size>MAX_MEMBER or total>MAX_TOTAL or (info.file_size and info.file_size>100*max(1,info.compress_size)):raise ValueError("ZIP expansion limit")
        if "manifest.json" not in names:raise ArchiveIncomplete("manifest missing")
        with z.open("manifest.json") as f:manifest=loads(f.read(2*1024**2+1))
        if not isinstance(manifest,dict) or set(manifest)!={"schema","files","complete"} or type(manifest["complete"]) is not bool:raise ValueError("malformed manifest")
        if manifest["schema"] not in ("project-exchange/v1","workspace-backup/v1"):raise ArchiveUnsupported("unsupported archive schema")
        if not manifest["complete"]:raise ArchiveIncomplete("manifest declares incomplete archive")
        if expected and manifest["schema"]!=expected:raise ArchiveUnsupported("archive kind mismatch")
        files=manifest["files"]
        if not isinstance(files,dict):raise ValueError("invalid file list")
        if set(files)-(names-{"manifest.json"}):raise ArchiveIncomplete("missing declared archive members")
        if set(files)!=names-{"manifest.json"}:raise ValueError("unexpected archive members")
        expected_root="project.json" if manifest["schema"]=="project-exchange/v1" else "catalog.sqlite"
        other_root="catalog.sqlite" if expected_root=="project.json" else "project.json"
        if expected_root not in files:raise ArchiveIncomplete("archive root missing")
        if other_root in files:raise ValueError("archive root mismatch")
        if manifest["schema"]=="project-exchange/v1" and "settings.json" in files:raise ValueError("unexpected settings")
        stage.mkdir(parents=True,exist_ok=True)
        for name,expected_file in sorted(files.items()):
            if not isinstance(expected_file,dict) or set(expected_file)!={"sha256","size"} or type(expected_file["size"]) is not int or not isinstance(expected_file["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",expected_file["sha256"]):
                raise ValueError("invalid file record")
            if z.getinfo(name).file_size!=expected_file["size"]:raise ValueError("member size mismatch")
            path=stage/name;path.parent.mkdir(exist_ok=True,parents=True)
            h=hashlib.sha256();n=0
            with z.open(name) as f,path.open("xb") as out:
                while chunk:=f.read(1024*1024):
                    n+=len(chunk)
                    if n>expected_file["size"]:raise ValueError("expanded size mismatch")
                    h.update(chunk);out.write(chunk)
            if {"sha256":h.hexdigest(),"size":n}!=expected_file:raise ValueError("member hash mismatch")
            if name.startswith("blobs/") and name[6:]!=h.hexdigest():raise ValueError("blob identity mismatch")
    return manifest

def verify(source):
    try:
        with tempfile.TemporaryDirectory() as td:
            manifest=_read_archive(source,Path(td))
            if manifest["schema"]=="project-exchange/v1":_validate_snapshot(Path(td))
            return {"status":"verified_integrity","scientific_validity":"not_assessed","manifest":manifest}
    except ArchiveIncomplete as exc:return {"status":"incomplete","error":str(exc),"scientific_validity":"not_assessed"}
    except ArchiveUnsupported as exc:return {"status":"unsupported","error":str(exc),"scientific_validity":"not_assessed"}
    except (ValueError,OSError,zipfile.BadZipFile,RuntimeError,TypeError,KeyError) as exc:
        return {"status":"corrupt","error":str(exc),"scientific_validity":"not_assessed"}

@serialized
def snapshot(lab,project):
    p=lab.project(project)
    def bodies(table):return [loads(r[0]) for r in lab.db.execute("SELECT body FROM "+table+" WHERE project=? ORDER BY id",(project,))]
    head=lab.db.execute("SELECT id FROM protocol_heads WHERE project=?",(project,)).fetchone()
    return {"schema":"project-exchange/v1","project":p.model_dump(mode="json"),"revisions":bodies("revisions"),
            "protocols":bodies("protocols"),"protocol_head":head[0] if head else None,
            "artifacts":bodies("artifacts"),"receipts":bodies("receipts"),
            "records":[{"kind":r[0],"id":r[1],"body":loads(r[2])} for r in lab.db.execute("SELECT kind,id,body FROM records WHERE project=? ORDER BY kind,id",(project,))],
            "edges":[loads(r[0]) for r in lab.db.execute("SELECT body FROM edges WHERE project=? ORDER BY source,target,relation",(project,))]}

@serialized
def export(lab,project,destination):
    snap=snapshot(lab,project)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);p=root/"project.json";p.write_bytes(canonical(snap,max_bytes=MAX_MEMBER))
        paths={"project.json":p}
        for art in lab.list_artifacts(project):
            if lab.verify_artifact(art.ref).integrity!="verified":raise ValueError("incomplete project: missing/corrupt artifact "+art.id)
            paths["blobs/"+art.ref.raw_digest]=lab.blobs/art.ref.raw_digest
        return _write_archive(destination,"project-exchange/v1",paths)

KINDS={"diagnostic","metadata_revision","collection","node","observation","observation_receipt","deviation","attempt","run","external_run","external_run_receipt","claim","review","capability","capability_receipt","discovery","report","comparison","import_origin","source_run","rerun","normalization","claim_transition","external_import_failure","project_state"}
def _validate_snapshot(root):
    snap=loads((root/"project.json").read_bytes(),max_bytes=MAX_MEMBER)
    if not isinstance(snap,dict) or set(snap)!={"schema","project","revisions","protocols","protocol_head","artifacts","receipts","records","edges"} or snap["schema"]!="project-exchange/v1":raise ValueError("project schema")
    from .contracts import Project, Observation
    p=Project.model_validate(snap["project"])
    for k in ("revisions","protocols","artifacts","receipts","records","edges"):
        if not isinstance(snap[k],list) or len(snap[k])>(25000 if k=="edges" else 10000):raise ValueError("snapshot record bounds")
    revs={};protos={};arts={}
    for obj in snap["revisions"]:
        r=ProjectRevision.model_validate(obj)
        if r.project_id!=p.id or r.id in revs:raise ValueError("revision identity")
        revs[r.id]=r
    for obj in snap["protocols"]:
        r=ProtocolRevision.model_validate(obj)
        if r.project_id!=p.id or r.id in protos:raise ValueError("protocol identity")
        protos[r.id]=r
    if p.revision not in revs or (snap["protocol_head"] is not None and snap["protocol_head"] not in protos):raise ValueError("missing head")
    if (revs[p.revision].title,revs[p.revision].archived)!=(p.title,p.archived):raise ValueError("project head metadata mismatch")
    for versions in (revs,protos):
        visited=set()
        for r in versions.values():
            chain=set();cur=r
            while cur is not None and cur.id not in visited:
                if cur.id in chain:raise ValueError("revision cycle")
                chain.add(cur.id)
                if cur.parent is not None and cur.parent not in versions:raise ValueError("missing parent")
                cur=versions.get(cur.parent)
            visited.update(chain)
    for obj in snap["artifacts"]:
        a=ArtifactVersion.model_validate(obj)
        if a.id in arts:raise ValueError("duplicate artifact")
        path=root/"blobs"/a.ref.raw_digest
        if not path.is_file() or path.stat().st_size!=a.size:raise ArchiveIncomplete("missing artifact bytes")
        arts[a.id]=a
    actual={x.name for x in (root/"blobs").iterdir()} if (root/"blobs").exists() else set()
    if actual!={a.ref.raw_digest for a in arts.values()}:raise ValueError("unreferenced archive blob")
    seen=set()
    for obj in snap["receipts"]:
        r=ImportReceipt.model_validate(obj)
        if r.id in seen or r.project_id!=p.id or r.artifact_id not in arts:raise ValueError("receipt ref")
        seen.add(r.id)
    from pydantic import TypeAdapter
    from .contracts import Identifier, CapabilityDescriptor
    identifier=TypeAdapter(Identifier)
    keys=set();nodes=set();node_kinds={}
    for r in snap["records"]:
        if not isinstance(r,dict) or set(r)!={"kind","id","body"} or r["kind"] not in KINDS or not isinstance(r["body"],dict) or (r["kind"],r["id"]) in keys:raise ValueError("unknown or duplicate research record")
        identifier.validate_python(r["id"])
        keys.add((r["kind"],r["id"]))
        body=r["body"];kind=r["kind"]
        if "id" in body and body["id"]!=r["id"]:raise ValueError("record id mismatch")
        if kind=="node":
            if body.get("kind") not in ("entity","activity","agent","external"):raise ValueError("node kind")
            if body["kind"]=="entity" and r["id"] not in arts:raise ValueError("entity artifact missing")
            nodes.add(r["id"]);node_kinds[r["id"]]=body["kind"]
        if kind in ("run","attempt"):
            run=ActivityRun.model_validate(body)
            if run.evidence=="observed" and any(ref not in arts for ref in run.outputs):raise ValueError("observed output missing")
        if kind=="claim":
            c=Claim.model_validate(body)
            if c.protocol not in protos:raise ValueError("claim protocol missing")
        if kind=="observation":
            ob=Observation.model_validate({k:v for k,v in body.items() if k not in ("exploratory","imported_unverified")})
            if ob.protocol not in protos or (ob.artifact and ob.artifact not in arts):raise ValueError("observation source missing")
        if kind=="external_run":ActivityRun.model_validate(body["run"])
        if kind=="capability":CapabilityDescriptor.model_validate(body["descriptor"])
        if kind=="project_state":
            if r["id"] not in revs or any(ref not in arts for ref in body["artifacts"]) or any(ref not in protos for ref in body["protocols"]):raise ValueError("project state reference missing")
    for r in snap["records"]:
        body=r["body"];kind=r["kind"]
        if kind=="claim":
            if body.get("parent") and ("claim",body["parent"]) not in keys:raise ValueError("claim parent missing")
            for link in body["links"]:
                target=link["target"]
                if target not in arts and not any((k,target) in keys for k in ("observation","run","external_run","deviation")):raise ValueError("claim evidence missing")
        if kind=="report":
            for ref in (body.get("html"),body.get("markdown")):
                if ref not in arts:raise ValueError("report render missing")
        if kind=="collection" and any(ref not in arts for ref in body.get("members",[])):raise ValueError("collection ref missing")
        if kind=="metadata_revision" and any(body.get(k) not in arts for k in ("from","to")):raise ValueError("metadata ref missing")
    adj={};indeg={n:0 for n in nodes};edges=set()
    for obj in snap["edges"]:
        e=ProvenanceEdge.model_validate(obj)
        key=(e.source,e.target,e.relation)
        if key in edges or e.source not in nodes or e.target not in nodes:raise ValueError("edge reference")
        edges.add(key)
        if e.relation=="derives":
            s,t=node_kinds[e.source],node_kinds[e.target]
            if s!="external" and t!="external" and {s,t}!={"entity","activity"}:raise ValueError("invalid derivation kinds")
            adj.setdefault(e.source,[]).append(e.target);indeg[e.target]+=1
    queue=[n for n in nodes if indeg[n]==0];n=0
    while queue:
        s=queue.pop();n+=1
        for t in adj.get(s,[]):
            indeg[t]-=1
            if not indeg[t]:queue.append(t)
    if n!=len(nodes):raise ValueError("derivation cycle")
    return snap

@serialized
def import_bundle(lab,source):
    with tempfile.TemporaryDirectory(dir=lab.stage) as td:
        root=Path(td);_read_archive(source,root,"project-exchange/v1")
        snap=_validate_snapshot(root);old=snap["project"];project=uid()
        revmap={r["id"]:uid() for r in snap["revisions"]};promap={r["id"]:uid() for r in snap["protocols"]}
        # Origin mapping is explicit; artifact refs and all project-scoped record IDs remain stable.
        def mapped(body):
            b=dict(body)
            if b.get("protocol") in promap:b["protocol"]=promap[b["protocol"]]
            return b
        existing=sum(p.stat().st_size for p in lab.blobs.iterdir() if p.is_file())
        raw={a["ref"]["raw_digest"] for a in snap["artifacts"]}
        missing=[h for h in raw if not (lab.blobs/h).exists()]
        if any((root/"blobs"/h).stat().st_size>lab.limits.artifact_bytes for h in raw):raise ValueError("artifact limit")
        if existing+sum((root/"blobs"/h).stat().st_size for h in missing)>lab.limits.workspace_bytes:raise ValueError("workspace quota")
        if len(snap["artifacts"])>lab.limits.records or len(snap["records"])>lab.limits.records or len(snap["edges"])>lab.limits.edges:raise ValueError("workspace record limit")
        with lab.transaction():
            if len(lab.list_projects())>=lab.limits.projects:raise ValueError("project limit")
            for h in raw:
                dest=lab.blobs/h
                if not dest.exists():os.replace(root/"blobs"/h,dest)
                if dest.is_symlink() or lab._file_digest(dest)[0]!=h:raise ValueError("existing blob integrity")
            lab.db.execute("INSERT INTO projects VALUES (?,?)",(project,revmap[old["revision"]]))
            for r in snap["revisions"]:
                r=dict(r);r.update(id=revmap[r["id"]],project_id=project,parent=revmap.get(r["parent"]))
                lab.db.execute("INSERT INTO revisions VALUES (?,?,?)",(r["id"],project,canonical(r)))
            for r in snap["protocols"]:
                r=dict(r);r.update(id=promap[r["id"]],project_id=project,parent=promap.get(r["parent"]))
                lab.db.execute("INSERT INTO protocols VALUES (?,?,?)",(r["id"],project,canonical(r)))
            if snap["protocol_head"]:lab.db.execute("INSERT INTO protocol_heads VALUES (?,?)",(project,promap[snap["protocol_head"]]))
            for obj in snap["artifacts"]:
                a=ArtifactVersion.model_validate(obj);lab.db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?)",(project,a.id,a.ref.raw_digest,a.size,a.bytes()))
            receiptmap={r["id"]:uid() for r in snap["receipts"]}
            for r in snap["receipts"]:
                r=dict(r);r.update(id=receiptmap[r["id"]],project_id=project);lab.db.execute("INSERT INTO receipts VALUES (?,?,?,?)",(r["id"],project,r["artifact_id"],canonical(r)))
            for rec in snap["records"]:
                b=mapped(rec["body"])
                if rec["kind"] in ("run","attempt"):
                    lab._put(project,"source_run",uid(),{"source_kind":rec["kind"],"source_record":rec["body"]})
                    b["evidence"]="imported_unverified"
                elif rec["kind"] in ("diagnostic","normalization","review","observation","claim_transition","rerun"):
                    b["imported_unverified"]=True
                record_id=rec["id"]
                if rec["kind"]=="project_state":
                    record_id=revmap[record_id];b["id"]=record_id
                    b["protocols"]=[promap[i] for i in b["protocols"]]
                    b["protocol_head"]=promap.get(b["protocol_head"])
                lab._put(project,rec["kind"],record_id,b)
            for e in snap["edges"]:
                e=dict(e);e["evidence"]="imported_unverified"
                lab.db.execute("INSERT INTO edges VALUES (?,?,?,?,?)",(project,e["source"],e["target"],e["relation"],canonical(e)))
            lab._put(project,"import_origin",uid(),{"project":old["id"],"revision_map":revmap,"protocol_map":promap,"receipt_map":receiptmap,"source_snapshot_digest":digest((root/"project.json").read_bytes()),"scientific_validity":"not_assessed"})
        return lab.project(project)
