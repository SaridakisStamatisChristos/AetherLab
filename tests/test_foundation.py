import hashlib
import io
import sqlite3
import pytest
from aetherlab import Workspace, Conflict, ScientificMetadata, Limits
from aetherlab.canonical import canonical, loads

def test_canonical():
    assert canonical({"b":1,"a":-0.0})==b'{"a":-0.0,"b":1}'
    assert loads(canonical({"id":9007199254740993}))["id"]==9007199254740993
    with pytest.raises(ValueError): loads('{"a":1,"a":2}')
    with pytest.raises(ValueError): loads('{"a":NaN}')
    with pytest.raises(ValueError): Limits(records=True)

def test_identity_and_receipts(tmp_path):
    with Workspace.open(tmp_path/"lab space Ω") as lab:
        p=lab.create_project("Calibration")
        a=lab.import_stream(p.id,io.BytesIO(b"abc"),"a.dat",metadata=ScientificMetadata(unit="m"))
        b=lab.import_stream(p.id,io.BytesIO(b"abc"),"b.dat",metadata=ScientificMetadata(unit="m"))
        c=lab.import_stream(p.id,io.BytesIO(b"abc"),"c.dat",metadata=ScientificMetadata(unit="cm"))
        assert a.id==b.id!=c.id
        assert a.ref.raw_digest==hashlib.sha256(b"abc").hexdigest()
        assert len(list(lab.blobs.iterdir()))==1
        assert lab.db.execute("SELECT count(*) FROM receipts").fetchone()[0]==3
        assert lab.verify_artifact(a.ref).integrity=="verified"
        (lab.blobs/a.ref.raw_digest).write_bytes(b"bad")
        assert lab.verify_artifact(a.ref).integrity=="corrupt"

def test_history_and_lock(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("old")
        with pytest.raises(Conflict): Workspace.open(tmp_path)
        q=lab.edit_project(p.id,p.revision,"new")
        with pytest.raises(Conflict): lab.edit_project(p.id,p.revision,"stale")
        r=lab.save_protocol(p.id,q.revision,"question",frozen=True)
        s=lab.save_protocol(p.id,r.id,"new question")
        assert s.parent==r.id
        assert lab.db.execute("SELECT count(*) FROM revisions").fetchone()[0]==2
    with Workspace.open(tmp_path) as lab: assert lab.project(p.id).title=="new"

def test_limits_and_rollback(tmp_path):
    with Workspace.open(tmp_path,Limits(artifact_bytes=3)) as lab:
        p=lab.create_project("p")
        with pytest.raises(ValueError): lab.import_stream(p.id,io.BytesIO(b"abcd"),"a")
        with pytest.raises(ValueError): lab.import_stream(p.id,io.BytesIO(b"a"),"../a")
        assert lab.list_artifacts(p.id)==[]
        assert list(lab.stage.iterdir())==[]
        with pytest.raises(RuntimeError):
            with lab.transaction():
                lab.db.execute("UPDATE projects SET head=? WHERE id=?",("temporary",p.id))
                raise RuntimeError("inject")
        assert lab.project(p.id)==p
        with pytest.raises(sqlite3.IntegrityError):
            with lab.transaction(): lab.db.execute("DELETE FROM projects")
        assert lab.project(p.id)==p
