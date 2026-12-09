"""Consistent workspace backups and explicit project revision comparison."""
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path
from .bundles import _write_archive,_read_archive
from .canonical import loads
from .workspace import Workspace

def backup(lab,destination):
    with tempfile.TemporaryDirectory() as td:
        dbpath=Path(td)/"catalog.sqlite"
        target=sqlite3.connect(dbpath)
        try:lab.db.backup(target)
        finally:target.close()
        paths={"catalog.sqlite":dbpath}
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
        conn=sqlite3.connect((root/"catalog.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
        try:
            conn.execute("PRAGMA trusted_schema=OFF")
            if conn.execute("PRAGMA user_version").fetchone()[0]!=1 or conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("backup database integrity")
            rows=conn.execute("SELECT DISTINCT raw,size FROM artifacts").fetchall()
            expected={r[0] for r in rows}
            actual={p.name for p in (root/"blobs").iterdir()} if (root/"blobs").exists() else set()
            if actual!=expected:raise ValueError("backup blob set")
            for h,n in rows:
                if (root/"blobs"/h).stat().st_size!=n:raise ValueError("backup artifact size")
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
    return {k:{"before":a[k],"after":b[k]} for k in ("title","archived") if a[k]!=b[k]}
