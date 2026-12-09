"""Consistent workspace backups and explicit project revision comparison."""
import os
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path
from .bundles import _write_archive,_read_archive
from .canonical import loads
from .workspace import Workspace,serialized

@serialized
def backup(lab,destination):
    with tempfile.TemporaryDirectory() as td:
        dbpath=Path(td)/"catalog.sqlite"
        target=sqlite3.connect(dbpath)
        try:lab.db.backup(target)
        finally:target.close()
        paths={"catalog.sqlite":dbpath,"settings.json":lab.path/"settings.json"}
        for p in lab.list_projects():
            for a in lab.list_artifacts(p.id):
                if lab.verify_artifact(a.ref).integrity!="verified":raise ValueError("incomplete workspace")
                paths["blobs/"+a.ref.raw_digest]=lab.blobs/a.ref.raw_digest
        return _write_archive(destination,"workspace-backup/v1",paths)

def restore(source,destination):
    dest=Path(destination).absolute()
    if dest.exists():raise ValueError("restore requires new location")
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        root=Path(td)/"workspace";_read_archive(source,root,"workspace-backup/v1")
        if (root/"settings.json").exists():
            from .contracts import Limits
            Limits.model_validate(loads((root/"settings.json").read_bytes()))
        conn=sqlite3.connect((root/"catalog.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
        try:
            conn.execute("PRAGMA trusted_schema=OFF")
            if conn.execute("PRAGMA user_version").fetchone()[0]!=1 or conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("backup database integrity")
            with Workspace.open(Path(td)/"reference") as reference:
                sql="SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"
                if [tuple(r) for r in conn.execute(sql)]!=[tuple(r) for r in reference.db.execute(sql)]:raise ValueError("unexpected backup schema")
            if conn.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("backup foreign key failure")
            rows=conn.execute("SELECT DISTINCT raw,size FROM artifacts").fetchall()
            if any(not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h) or type(n) is not int or n<0 for h,n in rows):raise ValueError("invalid backup artifact identity")
            expected={r[0] for r in rows}
            actual={p.name for p in (root/"blobs").iterdir()} if (root/"blobs").exists() else set()
            if actual!=expected:raise ValueError("backup blob set")
            for h,n in rows:
                if (root/"blobs"/h).stat().st_size!=n:raise ValueError("backup artifact size")
            from .contracts import ArtifactVersion
            for project,id,raw,size,body in conn.execute("SELECT project,id,raw,size,body FROM artifacts"):
                a=ArtifactVersion.model_validate(loads(body))
                if (a.id,a.ref.raw_digest,a.size)!=(id,raw,size):raise ValueError("backup catalog identity mismatch")
            if conn.execute("SELECT 1 FROM projects p LEFT JOIN revisions r ON r.id=p.head AND r.project=p.id WHERE r.id IS NULL").fetchone():raise ValueError("backup missing project revision")
        finally:conn.close()
        if dest.exists():raise ValueError("restore destination appeared")
        os.rename(root,dest)
    return str(dest)

def revision_diff(lab,project,before,after):
    def read(id):
        r=lab.db.execute("SELECT body FROM revisions WHERE project=? AND id=?",(project,id)).fetchone()
        if not r:raise KeyError("project revision")
        return loads(r[0])
    a,b=read(before),read(after)
    out={k:{"before":a[k],"after":b[k]} for k in ("title","archived") if a[k]!=b[k]}
    try:x,y=lab.record(project,"project_state",before),lab.record(project,"project_state",after)
    except KeyError:
        out["research_state"]={"status":"unavailable","reason":"historical revision predates explicit state capture"}
        return out
    def delta(old,new):
        old,new=set(old),set(new)
        return {"added":sorted(new-old),"removed":sorted(old-new)}
    for k in ("artifacts","protocols","edges"):
        d=delta(x[k],y[k])
        if d["added"] or d["removed"]:out[k]=d
    if x["protocol_head"]!=y["protocol_head"]:out["protocol_head"]={"before":x["protocol_head"],"after":y["protocol_head"]}
    for kind in sorted(set(x["records"])|set(y["records"])):
        old={r["id"]:r for r in x["records"].get(kind,[])}
        new={r["id"]:r for r in y["records"].get(kind,[])}
        d=delta(old,new)
        changed=[{"id":i,"before":old[i],"after":new[i]} for i in sorted(old.keys()&new.keys()) if old[i]!=new[i]]
        if d["added"] or d["removed"] or changed:
            out.setdefault("records",{})[kind]={**d,"changed":changed,"added_records":[new[i] for i in d["added"]],"removed_records":[old[i] for i in d["removed"]]}
    return out
