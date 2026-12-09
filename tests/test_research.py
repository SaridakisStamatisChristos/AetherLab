import json
import pytest
from aetherlab import Workspace, ComparisonPolicy
from aetherlab.activities import compute,run,rerun
from aetherlab.comparison import compare
from aetherlab.research import observe,add_claim,review_claim,import_run
from aetherlab.workspace import uid

def test_reference_math():
    s=compute("summary",{"values":[1,2,3,4,5]})
    assert s["mean"]==3 and s["sample_variance"]==2.5 and s["population_variance"]==2
    assert compute("summary",{"values":[1,None,3],"missing_policy":"omit"})["mean"]==2
    with pytest.raises(ValueError):compute("summary",{"values":[1,None,3]})
    fit=compute("least_squares",{"x":[0,1,2,3,4],"y":[1,3,5,7,9]})
    assert fit["coefficients"]==pytest.approx([1,2],abs=1e-12)
    with pytest.raises(ValueError):compute("least_squares",{"x":[[0,0],[1,2],[2,4]],"y":[1,3,5]})
    assert compute("trapezoid",{"x":[0,.5,2],"y":[0,1,4]})["integral"]==4
    with pytest.raises(ValueError):compute("trapezoid",{"x":[0,0],"y":[1,2]})
    assert compute("normal_sample",{"seed":7,"n":10})==compute("normal_sample",{"seed":7,"n":10})

def test_comparison():
    assert compare([1.0001,9.999],[1.,10.],ComparisonPolicy(atol=.0002,rtol=.0001)).outcome=="within_tolerance"
    assert compare([1.0001,9.999],[1.,10.],ComparisonPolicy(atol=0.,rtol=.00001)).failing_indices==[0,1]
    assert compare([1e308],[-1e308]).outcome=="mismatch"
    assert compare([1.],[1.],candidate_context={"unit":"m"},reference_context={"unit":"cm"}).outcome=="incomparable"
    assert compare([9007199254740993],[9007199254740994]).outcome=="mismatch"

def test_protocol_claim(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        protocol=lab.save_protocol(p.id,p.revision,"Question?",frozen=True)
        for id in ["a","b"]:
            observe(lab,p.id,{"id":id,"protocol":protocol.id,"logical_unit":id,"value":1})
        observe(lab,p.id,{"id":"a","protocol":protocol.id,"logical_unit":"a","value":1})
        assert len(lab.records(p.id,"observation"))==2
        assert len(lab.records(p.id,"observation_receipt"))==3
        c=add_claim(lab,p.id,{"id":"c","statement":"test","protocol":protocol.id,"links":[{"target":"a","relation":"supports"},{"target":"b","relation":"contradicts"}]})
        assert review_claim(lab,p.id,c.id,"reviewer","local review",c.id)["external_peer_review"] is False
        add_claim(lab,p.id,{"id":"c2","parent":"c","statement":"changed","protocol":protocol.id,"links":[]})
        with pytest.raises(ValueError):review_claim(lab,p.id,c.id,"reviewer","old",c.id)

def test_external_identity(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        obj={"schema":"research-run/v1","id":"r","origin":"A","activity":"external","activity_version":"1","status":"completed","started_at":"2026-01-01","outputs":["a"*64]}
        data=json.dumps(obj).encode()
        assert import_run(lab,p.id,data)["integrity"]=="incomplete"
        assert not import_run(lab,p.id,data)["local_execution"]
        assert len(lab.records(p.id,"external_run"))==1
        assert len(lab.records(p.id,"external_run_receipt"))==2
        obj["status"]="failed"
        with pytest.raises(ValueError):import_run(lab,p.id,json.dumps(obj).encode())
        assert not lab.records(p.id,"run")

def test_worker(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        with pytest.raises(ValueError):run(lab,p.id,"summary",{"values":[1,2]})
        r=run(lab,p.id,"summary",{"values":[1,2,3]},approved=True)
        assert r.status=="completed",r.warnings
        q=rerun(lab,p.id,r.id,approved=True)
        assert q.status=="completed" and r.outputs==q.outputs and r.id!=q.id
        assert run(lab,p.id,"summary",{"values":[]},approved=True).status=="invalid"
