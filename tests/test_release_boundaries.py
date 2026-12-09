import io
import json
import threading
import pytest
from aetherlab import Workspace,ScientificMetadata
from aetherlab.contracts import Limits
from aetherlab import recovery
from aetherlab.comparison import compare_artifacts

def test_configuration_backup(tmp_path):
    limits=Limits(artifact_bytes=1024)
    with Workspace.open(tmp_path/"lab",limits) as lab:
        p=lab.create_project("p")
        recovery.backup(lab,tmp_path/"backup.zip")
    with Workspace.open(tmp_path/"lab") as lab:assert lab.limits==limits
    with pytest.raises(ValueError):Workspace.open(tmp_path/"lab",Limits())
    recovery.restore(tmp_path/"backup.zip",tmp_path/"restored")
    with Workspace.open(tmp_path/"restored") as lab:assert lab.limits==limits and lab.project(p.id)==p
    (tmp_path/"lab"/"settings.json").write_text('{"arbitrary_command":"run"}')
    with pytest.raises(ValueError):Workspace.open(tmp_path/"lab")

def test_concurrent_duplicate_import(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("concurrent").id
        outcomes=[];errors=[]
        def run(i):
            try:outcomes.append(lab.import_stream(p,io.BytesIO(b"same"),f"input{i}.dat"))
            except Exception as e:errors.append(e)
        workers=[threading.Thread(target=run,args=(i,)) for i in range(8)]
        for w in workers:w.start()
        for w in workers:w.join()
        assert not errors
        assert len({a.id for a in outcomes})==1
        assert len(list(lab.blobs.iterdir()))==1
        assert lab.db.execute("SELECT count(*) FROM receipts").fetchone()[0]==8

def test_json_and_metadata_comparison(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        a=lab.import_stream(p,io.BytesIO(b'{"x":1,"y":2}'),"a.json","scalar/v1","json")
        b=lab.import_stream(p,io.BytesIO(b'{"y":2, "x":1}'),"b.json","scalar/v1","json")
        assert compare_artifacts(lab,p,a.id,b.id).outcome=="semantic_match"
        c=lab.import_stream(p,io.BytesIO(b'{"x":1,"y":2}'),"c.json","scalar/v1","json",ScientificMetadata(extension={"metric":"other"}))
        assert compare_artifacts(lab,p,a.id,c.id).outcome=="incomparable"
        assert compare_artifacts(lab,p,a.id,"a"*64).outcome=="missing"
