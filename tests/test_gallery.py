import pytest
from aetherlab import Workspace
from aetherlab.gallery import definitions,exercise,load
from aetherlab.bundles import export,verify

@pytest.mark.parametrize("id",[f"EX{i:02}" for i in range(1,19)])
def test_gallery(id,tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        e=exercise(lab,id,True);r=e["result"]
        assert r
        if id=="EX01":assert r["output"]["values"]["mean"]==2
        if id=="EX02":assert r["same_semantic"] and r["different_unit"]
        if id=="EX03":assert r["rows"][0]["cells"][0]["int64"]=="9007199254740993"
        if id=="EX04":
            assert r["output"]["values"]["sample_variance"]==2.5
            column=lab.record(e["project"],"run",r["column_run"])
            from aetherlab.canonical import loads
            output=loads(lab.read_artifact(e["project"],column["outputs"][0]))["values"]
            assert output["mean"]==2 and output["missing"]==1
        if id=="EX05":assert r["output"]["values"]["coefficients"]==pytest.approx([1,2]) and r["rank_failure"]=="invalid"
        if id=="EX06":assert r["output"]["values"]["integral"]==9
        if id=="EX07":assert r["repeat_same_output"]
        if id=="EX08":
            assert r=={"tolerance":"within_tolerance","tight":"mismatch","unit":"incomparable"}
            assert any(x["activity"]=="residuals" and x["status"]=="completed" for x in lab.records(e["project"],"run"))
        if id=="EX09":assert r["original"]==r["observation_protocol"]!=r["amended"]
        if id=="EX10":assert r["status"]=="reviewed"
        if id=="EX11":assert len(r["ancestors"])==6
        if id=="EX12":assert r["status"]=="invalid" and "output" not in r
        if id=="EX13":assert r["logical_runs"]==1 and r["receipts"]==2 and not r["local_execution"]
        if id=="EX14":assert not r["executed"]
        if id=="EX15":assert all(x["state"]=="conflict" for x in r["entries"]) and r["availability"]==["unavailable"]
        if id=="EX16":assert len(r["search"]["items"])==2
        if id=="EX17":assert lab.read_artifact(e["project"],r["html"]).startswith(b"<!doctype html>")
        if id=="EX18":assert r["verification"]=="verified_integrity" and r["exact_bytes"] and r["restored"]
        path=tmp_path/"example.zip";export(lab,e["project"],path)
        assert verify(path)["status"]=="verified_integrity"
def test_gallery_load_inert(tmp_path):
    assert len(definitions())==18
    with Workspace.open(tmp_path) as lab:
        e=load(lab,"EX05")
        assert not e["executed"] and not lab.records(e["project"]["id"],"run")
