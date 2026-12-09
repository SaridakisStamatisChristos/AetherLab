import io
import json
import hashlib
import pytest
from aetherlab import Workspace
from aetherlab.exchange import manifest,export_file
from aetherlab.bundles import export,import_bundle,verify
from aetherlab.recovery import revision_diff
from aetherlab.research import add_claim,observe,import_run,review_queue
from aetherlab.activities import run

def test_project_snapshot_delta_and_import(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("before");pr=lab.save_protocol(p.id,p.revision,"Question",frozen=True)
        a=lab.import_stream(p.id,io.BytesIO(b"abc"),"raw.dat")
        observe(lab,p.id,{"id":"obs","protocol":pr.id,"logical_unit":"u","value":2,"artifact":a.id})
        add_claim(lab,p.id,{"id":"c","protocol":pr.id,"statement":"Fixture claim","links":[{"target":"obs","relation":"supports"}]})
        after=lab.edit_project(p.id,p.revision,"after")
        d=revision_diff(lab,p.id,p.revision,after.revision)
        assert d["artifacts"]["added"]==[a.id]
        assert d["protocol_head"]["after"]==pr.id
        assert d["records"]["claim"]["added"]==["c"]
        assert d["records"]["observation"]["added"]==["obs"]
        path=tmp_path/"project.zip";export(lab,p.id,path)
        assert verify(path)["status"]=="verified_integrity"
        q=import_bundle(lab,path);origin=lab.records(q.id,"import_origin")[-1]
        m=origin["revision_map"]
        d2=revision_diff(lab,q.id,m[p.revision],m[after.revision])
        assert d2["artifacts"]==d["artifacts"] and d2["records"]["claim"]["added"]==["c"]
        assert review_queue(lab,q.id)["unverified"][0]["id"]=="c"

def test_manifest_export_independent_consumer(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("p").id
        a=lab.import_stream(p,io.BytesIO(b"abc"),"raw.dat")
        target=tmp_path/"artifact.json"
        out=export_file(lab,p,"artifact",a.id,target)
        # Standard-library independent consumer; no AetherLab canonicalization.
        raw=target.read_bytes();m=json.loads(raw)
        assert hashlib.sha256(raw).hexdigest()==out["sha256"]
        assert m["schema"]=="artifact-ref/v1"
        assert m["artifact"]["ref"]["raw_digest"]==hashlib.sha256(b"abc").hexdigest()
        assert hashlib.sha256(json.dumps(m["artifact"]["ref"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()==m["id"]
        with pytest.raises(FileExistsError):export_file(lab,p,"artifact",a.id,target)
        r=run(lab,p,"summary",{"values":[1,2,3]},approved=True)
        runfile=tmp_path/"run.json";export_file(lab,p,"run",r.id,runfile)
        imported=import_run(lab,p,runfile.read_bytes())
        assert not imported["local_execution"] and imported["integrity"]=="verified_integrity"
        assert len(lab.records(p,"run"))==1
