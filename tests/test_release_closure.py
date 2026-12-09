import io
import json
import os
import subprocess
import sys
import threading
import zipfile
import pytest
from aetherlab import Workspace
from aetherlab.activities import run
from aetherlab.bundles import export,verify
from aetherlab.contracts import Limits,decode_record
from aetherlab.canonical import canonical

def test_explicit_version_registry():
    assert decode_record(Limits,canonical({"schema_version":1}))==Limits()
    for v in (2,True,0):
        raw=canonical({"schema_version":v})
        with pytest.raises(ValueError,match="unsupported record schema"):decode_record(Limits,raw)
        assert raw==canonical({"schema_version":v})

def test_archive_distinct_integrity_states(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("p").id
        lab.import_stream(p,io.BytesIO(b"abc"),"a")
        good=tmp_path/"good.zip";export(lab,p,good)
    with zipfile.ZipFile(good) as z:files={n:z.read(n) for n in z.namelist()}
    for status in ("unsupported","incomplete","corrupt"):
        target=tmp_path/(status+".zip")
        with zipfile.ZipFile(target,"w") as z:
            for n,data in files.items():
                if n=="manifest.json":
                    m=json.loads(data)
                    if status=="unsupported":m["schema"]="future/v9"
                    if status=="incomplete":m["complete"]=False
                    data=canonical(m)
                if status=="corrupt" and n.startswith("blobs/"):data=b"bad"
                z.writestr(n,data)
        assert verify(target)["status"]==status

def test_bundle_import_abrupt_commit(tmp_path):
    with Workspace.open(tmp_path/"source") as lab:
        p=lab.create_project("source").id
        lab.import_stream(p,io.BytesIO(b"evidence"),"a")
        archive=tmp_path/"project.zip";export(lab,p,archive)
    target=tmp_path/"target"
    with Workspace.open(target) as lab:original=lab.create_project("original")
    code="""
import sys,os
from aetherlab import Workspace
from aetherlab.bundles import import_bundle
with Workspace.open(sys.argv[1]) as lab:
    lab._fault=lambda point: os._exit(81) if point=='before_commit' else None
    import_bundle(lab,sys.argv[2])
"""
    r=subprocess.run([sys.executable,"-c",code,str(target),str(archive)],capture_output=True,timeout=30)
    assert r.returncode==81,r.stderr
    with Workspace.open(target) as lab:
        assert lab.list_projects()==[original]
        assert lab.recovery()["orphans"]
        assert lab.recovery()["database"]=="ok"

def test_serialized_reference_workers(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        runs=[];errors=[]
        def execute():
            try:runs.append(run(lab,p,"summary",{"values":[1,2]},approved=True))
            except Exception as e:errors.append(e)
        workers=[threading.Thread(target=execute) for _ in range(2)]
        for t in workers:t.start()
        for t in workers:t.join()
        assert not errors and len(runs)==2
        a,b=sorted(runs,key=lambda r:r.started_at)
        assert a.status==b.status=="completed"
        assert a.finished_at<=b.started_at
