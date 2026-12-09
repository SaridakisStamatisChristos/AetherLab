"""SQLite workspace, one local writer, immutable content-addressed blobs."""
import contextlib
import functools
import hashlib
import os
import sqlite3
import stat
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from .canonical import canonical, loads, digest
from .contracts import (Limits, Project, ProjectRevision, ScientificMetadata,
    ArtifactRef, ArtifactVersion, ImportReceipt, IntegrityFinding, ProtocolRevision)

def uid(): return uuid.uuid4().hex
def now(): return datetime.now(timezone.utc).isoformat()
class Conflict(ValueError): pass

def serialized(method):
    @functools.wraps(method)
    def guarded(self,*args,**kwargs):
        with self._mutex:return method(self,*args,**kwargs)
    return guarded

class Workspace:
    def __init__(self,path,limits=None):
        self.path=Path(path).resolve()
        requested=Limits.model_validate(limits) if limits is not None and not isinstance(limits,Limits) else limits
        self.limits=requested or Limits()
        self._mutex=threading.RLock()
        self.path.mkdir(parents=True,exist_ok=True)
        self.blobs=self.path/"blobs"; self.blobs.mkdir(exist_ok=True)
        self.stage=self.path/"staging"; self.stage.mkdir(exist_ok=True)
        self.lock=(self.path/"writer.lock").open("a+b")
        try:
            self._lock()
            settings=self.path/"settings.json"
            if settings.exists():
                with settings.open("rb") as f:self.limits=Limits.model_validate(loads(f.read(2*1024**2+1)))
                if requested is not None and self.limits!=requested:raise ValueError("workspace settings conflict; existing limits preserved")
            else:
                fd,temp=tempfile.mkstemp(dir=self.path)
                try:
                    with os.fdopen(fd,"wb") as f:f.write(self.limits.bytes());f.flush();os.fsync(f.fileno())
                    os.replace(temp,settings)
                finally:Path(temp).unlink(missing_ok=True)
            self.db=sqlite3.connect(self.path/"catalog.sqlite",isolation_level=None,timeout=5,check_same_thread=False)
            self.db.row_factory=sqlite3.Row
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA trusted_schema=OFF")
            version=self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0,1): raise ValueError("unsupported workspace schema")
            if version==0:
                self.db.executescript("""
BEGIN;
CREATE TABLE projects(id TEXT PRIMARY KEY, head TEXT NOT NULL);
CREATE TABLE revisions(id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id), body BLOB NOT NULL);
CREATE TABLE artifacts(project TEXT NOT NULL REFERENCES projects(id), id TEXT NOT NULL, raw TEXT NOT NULL, size INTEGER NOT NULL, body BLOB NOT NULL, PRIMARY KEY(project,id));
CREATE TABLE receipts(id TEXT PRIMARY KEY, project TEXT NOT NULL, artifact TEXT NOT NULL, body BLOB NOT NULL, FOREIGN KEY(project,artifact) REFERENCES artifacts(project,id));
CREATE TABLE protocols(id TEXT PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id), body BLOB NOT NULL);
CREATE TABLE protocol_heads(project TEXT PRIMARY KEY REFERENCES projects(id), id TEXT NOT NULL REFERENCES protocols(id));
CREATE TABLE audit(id TEXT PRIMARY KEY, body BLOB NOT NULL);
CREATE TABLE records(project TEXT NOT NULL REFERENCES projects(id), kind TEXT NOT NULL, id TEXT NOT NULL, body BLOB NOT NULL, PRIMARY KEY(project,kind,id));
CREATE TABLE edges(project TEXT NOT NULL REFERENCES projects(id), source TEXT NOT NULL, target TEXT NOT NULL, relation TEXT NOT NULL, body BLOB NOT NULL, PRIMARY KEY(project,source,target,relation));
PRAGMA user_version=1;
COMMIT;
""")
        except BaseException:
            if hasattr(self,"db"): self.db.close()
            self.lock.close()
            raise

    def _lock(self):
        try:
            if os.name=="nt":
                import msvcrt
                self.lock.seek(0)
                if not self.lock.read(1):
                    self.lock.write(b"0"); self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc: raise Conflict("workspace writer unavailable") from exc

    @classmethod
    def open(cls,path,limits=None): return cls(path,limits)
    @serialized
    def close(self): self.db.close(); self.lock.close()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()

    @contextlib.contextmanager
    def transaction(self):
        # Savepoints permit multi-operation publication under one outer commit.
        with self._mutex:
            nested=self.db.in_transaction
            name="s_"+uid()
            self.db.execute("SAVEPOINT "+name if nested else "BEGIN IMMEDIATE")
            try:
                yield
                if nested:self.db.execute("RELEASE "+name)
                else:
                    self._check_quota()
                    self._fault("before_commit")
                    self.db.commit()
                    self._fault("after_commit")
            except BaseException:
                if nested:
                    self.db.execute("ROLLBACK TO "+name);self.db.execute("RELEASE "+name)
                else:self.db.rollback()
                raise

    def _fault(self,point):
        """Internal fault-injection seam; never configured by imported data."""

    def _check_quota(self):
        pages=self.db.execute("PRAGMA page_count").fetchone()[0]
        page_size=self.db.execute("PRAGMA page_size").fetchone()[0]
        blob_bytes=sum(p.stat().st_size for p in self.blobs.iterdir() if p.is_file())
        if pages*page_size+blob_bytes>self.limits.workspace_bytes:raise ValueError("workspace quota including catalog")

    def _audit(self,action,target):
        id=uid()
        self.db.execute("INSERT INTO audit VALUES (?,?)",(id,canonical(dict(id=id,action=action,target=target,created_at=now()))))

    @serialized
    def project(self,id):
        row=self.db.execute("SELECT r.body FROM projects p JOIN revisions r ON r.id=p.head WHERE p.id=?",(id,)).fetchone()
        if row is None: raise KeyError("project not found")
        rev=ProjectRevision.model_validate(loads(row[0]))
        return Project(id=id,revision=rev.id,title=rev.title,archived=rev.archived)

    @serialized
    def list_projects(self):
        return [self.project(r[0]) for r in self.db.execute("SELECT id FROM projects ORDER BY id")]

    @serialized
    def create_project(self,title):
        id,rev_id=uid(),uid()
        rev=ProjectRevision(id=rev_id,project_id=id,title=title,created_at=now())
        with self.transaction():
            if self.db.execute("SELECT count(*) FROM projects").fetchone()[0]>=self.limits.projects: raise ValueError("project limit")
            self.db.execute("INSERT INTO projects VALUES (?,?)",(id,rev_id))
            self.db.execute("INSERT INTO revisions VALUES (?,?,?)",(rev_id,id,rev.bytes()))
            self._audit("create_project",id)
            self._capture_project_state(id,rev_id)
        return self.project(id)

    @serialized
    def edit_project(self,id,expected_revision,title,archived=False):
        with self.transaction():
            if self.project(id).revision!=expected_revision: raise Conflict("stale project revision")
            if self.db.execute("SELECT count(*) FROM revisions WHERE project=?",(id,)).fetchone()[0]>=10000: raise ValueError("revision limit")
            rev=ProjectRevision(id=uid(),project_id=id,parent=expected_revision,title=title,archived=archived,created_at=now())
            self.db.execute("INSERT INTO revisions VALUES (?,?,?)",(rev.id,id,rev.bytes()))
            self.db.execute("UPDATE projects SET head=? WHERE id=?",(rev.id,id))
            self._audit("edit_project",id)
            self._capture_project_state(id,rev.id)
        return self.project(id)

    def _capture_project_state(self,project,revision):
        """Freeze research-state references at an explicit project revision."""
        head=self.db.execute("SELECT id FROM protocol_heads WHERE project=?",(project,)).fetchone()
        kinds=("claim","observation","deviation","run","external_run","review","claim_transition","report","comparison","collection","metadata_revision")
        records={k:[] for k in kinds}
        for kind,id,body in self.db.execute("SELECT kind,id,body FROM records WHERE project=? ORDER BY kind,id",(project,)):
            if kind not in records:continue
            value=loads(body)
            status=value.get("status")
            if kind=="external_run":status=value.get("run",{}).get("status")
            records[kind].append({"id":id,"digest":digest(body),"status":status})
        refs=[r[0] for r in self.db.execute("SELECT id FROM artifacts WHERE project=? ORDER BY id",(project,))]
        protocols=[r[0] for r in self.db.execute("SELECT id FROM protocols WHERE project=? ORDER BY id",(project,))]
        edges=[digest(r[0]) for r in self.db.execute("SELECT body FROM edges WHERE project=? ORDER BY source,target,relation",(project,))]
        self._put(project,"project_state",revision,{"id":revision,"artifacts":refs,"protocols":protocols,"protocol_head":head[0] if head else None,"records":records,"edges":edges})

    @serialized
    def checkpoint_project(self,project,expected_revision):
        p=self.project(project)
        return self.edit_project(project,expected_revision,p.title,p.archived)

    @serialized
    def save_protocol(self,project_id,expected_revision,question,**fields):
        with self.transaction():
            project=self.project(project_id)
            row=self.db.execute("SELECT id FROM protocol_heads WHERE project=?",(project_id,)).fetchone()
            parent=row[0] if row else None
            if (parent or project.revision)!=expected_revision: raise Conflict("stale protocol revision")
            if self.db.execute("SELECT count(*) FROM protocols WHERE project=?",(project_id,)).fetchone()[0]>=10000: raise ValueError("revision limit")
            rev=ProtocolRevision(id=uid(),project_id=project_id,parent=parent,question=question,created_at=now(),**fields)
            self.db.execute("INSERT INTO protocols VALUES (?,?,?)",(rev.id,project_id,rev.bytes()))
            self.db.execute("INSERT INTO protocol_heads VALUES (?,?) ON CONFLICT(project) DO UPDATE SET id=excluded.id",(project_id,rev.id))
            self._audit("save_protocol",rev.id)
        return rev

    @serialized
    def artifact(self,project_id,id):
        row=self.db.execute("SELECT body FROM artifacts WHERE project=? AND id=?",(project_id,id)).fetchone()
        if not row: raise KeyError("artifact not found")
        return ArtifactVersion.model_validate(loads(row[0]))

    @serialized
    def list_artifacts(self,project_id):
        return [ArtifactVersion.model_validate(loads(r[0])) for r in self.db.execute("SELECT body FROM artifacts WHERE project=? ORDER BY id",(project_id,))]

    @serialized
    def import_file(self,project_id,path,schema="opaque/v1",format="opaque",metadata=None):
        path=Path(path)
        for part in (path.absolute(),*path.absolute().parents):
            if part.is_symlink(): raise ValueError("symlink not admitted")
        if not stat.S_ISREG(path.stat().st_mode): raise ValueError("not a regular file")
        with path.open("rb") as stream:
            return self.import_stream(project_id,stream,path.name,schema,format,metadata)

    @serialized
    def import_stream(self,project_id,stream,source,schema="opaque/v1",format="opaque",metadata=None):
        self.project(project_id)
        if not source or len(source)>255 or any(ord(c)<32 or c in '/\\:<>"|?*' for c in source) or source in (".",".."):
            raise ValueError("invalid source filename")
        stem=source.split(".")[0].upper()
        if source.endswith((".", " ")) or stem in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:
            raise ValueError("reserved source filename")
        metadata=metadata or ScientificMetadata()
        if not isinstance(metadata,ScientificMetadata): metadata=ScientificMetadata.model_validate(metadata)
        hash_=hashlib.sha256(); size=0
        fd,tmp=tempfile.mkstemp(dir=self.stage)
        try:
            with os.fdopen(fd,"wb") as target:
                while chunk:=stream.read(1024*1024):
                    size+=len(chunk)
                    if size>self.limits.artifact_bytes: raise ValueError("artifact limit")
                    hash_.update(chunk); target.write(chunk)
                target.flush(); os.fsync(target.fileno())
            self._fault("after_stage")
            raw=hash_.hexdigest()
            ref=ArtifactRef(format=format,declared_schema=schema,raw_digest=raw,metadata_digest=digest(metadata.bytes()))
            artifact=ArtifactVersion(ref=ref,metadata=metadata,size=size)
            dest=self.blobs/raw
            with self.transaction():
                count=self.db.execute("SELECT count(*) FROM artifacts WHERE project=?",(project_id,)).fetchone()[0]
                exists=self.db.execute("SELECT 1 FROM artifacts WHERE project=? AND id=?",(project_id,artifact.id)).fetchone()
                if not exists and count>=self.limits.records: raise ValueError("catalog record limit")
                used=sum(p.stat().st_size for p in self.blobs.iterdir() if p.is_file())
                if not dest.exists():
                    if used+size>self.limits.workspace_bytes: raise ValueError("workspace quota")
                    os.replace(tmp,dest)
                    self._fault("after_rename")
                if dest.is_symlink() or self._file_digest(dest)!=(raw,size): raise ValueError("blob integrity error")
                self.db.execute("INSERT OR IGNORE INTO artifacts VALUES (?,?,?,?,?)",(project_id,artifact.id,raw,size,artifact.bytes()))
                receipt=ImportReceipt(id=uid(),project_id=project_id,artifact_id=artifact.id,source=source,imported_at=now())
                self.db.execute("INSERT INTO receipts VALUES (?,?,?,?)",(receipt.id,project_id,artifact.id,receipt.bytes()))
                self._audit("import_artifact",artifact.id)
            return artifact
        finally: Path(tmp).unlink(missing_ok=True)

    def _file_digest(self,path):
        h=hashlib.sha256(); size=0
        with path.open("rb") as stream:
            while chunk:=stream.read(1024*1024):
                size+=len(chunk)
                if size>self.limits.artifact_bytes: raise ValueError("artifact limit")
                h.update(chunk)
        return h.hexdigest(),size

    @serialized
    def verify_artifact(self,ref):
        path=self.blobs/ref.raw_digest
        status="missing"
        if path.is_file() and not path.is_symlink():
            try: status="verified" if self._file_digest(path)[0]==ref.raw_digest else "corrupt"
            except (OSError,ValueError): status="corrupt"
        return IntegrityFinding(artifact_id=ref.semantic_digest,integrity=status)

    @serialized
    def read_artifact(self,project_id,id):
        art=self.artifact(project_id,id)
        if self.verify_artifact(art.ref).integrity!="verified": raise ValueError("artifact integrity error")
        with (self.blobs/art.ref.raw_digest).open("rb") as stream:
            data=stream.read(self.limits.artifact_bytes+1)
        if len(data)!=art.size or digest(data)!=art.ref.raw_digest: raise ValueError("artifact changed")
        return data

    @serialized
    def gc(self,confirm=False):
        # All historical catalog versions remain roots, including pinned reports.
        import re
        with self._mutex:
            known={r[0] for r in self.db.execute("SELECT DISTINCT raw FROM artifacts")}
            paths=[p for p in self.blobs.iterdir() if p.name not in known and re.fullmatch("[0-9a-f]{64}",p.name) and p.is_file() and not p.is_symlink()]
            result={"orphans":sorted(p.name for p in paths),"removed":[],"dry_run":not confirm}
            if confirm is True:
                for p in paths:p.unlink();result["removed"].append(p.name)
                with self.transaction():self._audit("gc",uid())
            return result

    @serialized
    def recovery(self):
        known={r[0] for r in self.db.execute("SELECT DISTINCT raw FROM artifacts")}
        return dict(database=self.db.execute("PRAGMA integrity_check").fetchone()[0],
                    staging=sorted(p.name for p in self.stage.iterdir()),
                    orphans=sorted(p.name for p in self.blobs.iterdir() if p.name not in known),
                    findings=[self.verify_artifact(ArtifactVersion.model_validate(loads(r[0])).ref).model_dump() for r in self.db.execute("SELECT body FROM artifacts")])

    @serialized
    def records(self,project,kind):
        return [loads(r[0]) for r in self.db.execute("SELECT body FROM records WHERE project=? AND kind=? ORDER BY id",(project,kind))]

    @serialized
    def record(self,project,kind,id):
        row=self.db.execute("SELECT body FROM records WHERE project=? AND kind=? AND id=?",(project,kind,id)).fetchone()
        if row is None: raise KeyError("record not found")
        return loads(row[0])

    def _put(self,project,kind,id,body):
        data=canonical(body)
        existing=self.db.execute("SELECT body FROM records WHERE project=? AND kind=? AND id=?",(project,kind,id)).fetchone()
        if existing:
            if existing[0]!=data: raise Conflict("immutable record identity conflict")
            return False
        if self.db.execute("SELECT count(*) FROM records WHERE project=?",(project,)).fetchone()[0]>=self.limits.records: raise ValueError("record limit")
        self.db.execute("INSERT INTO records VALUES (?,?,?,?)",(project,kind,id,data))
        self._audit(kind,id)
        return True

    @serialized
    def put_record(self,project,kind,id,body):
        with self.transaction(): return self._put(project,kind,id,body)
