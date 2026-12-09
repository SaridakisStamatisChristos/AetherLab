import io
import json
import pytest
from aetherlab import Workspace
from aetherlab.canonical import canonical,digest
from aetherlab.research import import_run,observe,add_claim,claim_findings
from aetherlab.capabilities import register
from aetherlab.bundles import export,import_bundle,verify
from aetherlab.service import Service
from aetherlab.activities import run

def test_external_bytes_and_failed_intake(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        data=b'{"schema":"research-run/v1","id":"r","origin":"a","activity":"external","activity_version":"1","status":"failed","started_at":"2026-01-01"}\n'
        r=import_run(lab,p,data)
        assert not r["local_execution"]
        receipt=lab.records(p,"external_run_receipt")[0]
        assert lab.read_artifact(p,receipt["manifest"])==data
        broken=b'{"bad":1,"bad":2}'
        with pytest.raises(ValueError):import_run(lab,p,broken)
        f=lab.records(p,"external_import_failure")[0]
        assert lab.read_artifact(p,f["manifest"])==broken
        assert not lab.records(p,"run")

def test_descriptor_original_bytes(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        data=b'{"namespace":"a","id":"x","version":"1","input_schemas":[],"output_schemas":[]} \n'
        r=register(lab,p,data)
        assert lab.read_artifact(p,r["source_artifact"])==data
        assert r["digest"]==digest(data)

def test_neutral_bundle_never_upgrades_observation_or_review(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("p")
        protocol=lab.save_protocol(p.id,p.revision,"Question",frozen=True)
        observe(lab,p.id,{"id":"obs","protocol":protocol.id,"logical_unit":"x","value":2})
        add_claim(lab,p.id,{"id":"c","protocol":protocol.id,"statement":"User statement","links":[{"target":"obs","relation":"supports"}]})
        from aetherlab.research import review_claim
        review_claim(lab,p.id,"c","local user","example","c")
        path=tmp_path/"project.zip";export(lab,p.id,path)
        q=import_bundle(lab,path)
        assert lab.record(q.id,"observation","obs")["imported_unverified"]
        assert lab.records(q.id,"review")[0]["imported_unverified"]
        assert claim_findings(lab,q.id,"c")[0]["imported"]
        second=tmp_path/"second.zip";export(lab,q.id,second)
        assert verify(second)["status"]=="verified_integrity"

def test_public_service_cannot_forge_observed_edge(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        with pytest.raises(ValueError,match="user-declared"):
            Service(lab).dispatch("edge",{"project":p,"edge":{"source":"a","target":"b","relation":"derives","evidence":"observed"}})

def test_worker_cancel_and_timeout(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        cancelled=run(lab,p,"normal_sample",{"seed":7,"n":100},approved=True,cancel=lambda:True)
        assert cancelled.status=="cancelled" and not cancelled.outputs
        timed=run(lab,p,"normal_sample",{"seed":7,"n":100},approved=True,timeout=.000001)
        assert timed.status=="failed" and not timed.outputs
        assert len(lab.records(p,"run"))==2
        import multiprocessing
        assert not multiprocessing.active_children()
