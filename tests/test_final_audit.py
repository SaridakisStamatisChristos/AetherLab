import io
import json
import subprocess
import sys
import sqlite3
import re
import pytest
from aetherlab import Workspace,ScientificMetadata
from aetherlab.catalog import search,rebuild_index
from aetherlab.activities import run
from aetherlab.canonical import loads

def test_fts_fallback_oracle_and_rebuild(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        texts=["Straße α","STRASSE β","καλημέρα Ω","a_b γ","α β","punctuation!!!","same title"]*15
        items=[]
        with lab.transaction():
            for i,t in enumerate(texts):
                a=lab.import_stream(p,io.BytesIO(str(i).encode()),f"{i}.dat",metadata=ScientificMetadata(title=t))
                items.append((a.id,t))
        def oracle(q):
            qset=set(re.findall(r"\w+",q.casefold()))
            return sorted(i for i,t in items if qset<=set(re.findall(r"\w+",t.casefold())))
        available=rebuild_index(lab,p)["index"]=="fts5"
        for q in ["strasse","α","Ω","a_b","!!!","α β","' OR 1=1 --","same"]:
            ref=oracle(q)
            for mode in ("fallback","auto","fts5") if available else ("fallback","auto"):
                got=search(lab,p,q,limit=200,index_mode=mode)
                assert [x["id"] for x in got["items"]]==ref
        a=lab.import_stream(p,io.BytesIO(b"new"),"new",metadata=ScientificMetadata(title="α"))
        got=search(lab,p,"α",limit=200)
        assert a.id in [x["id"] for x in got["items"]]
        if available:assert got["index"]=="fts5" and got["freshness"]=="rebuilt"

def test_bound_unit_compatibility_and_integral(tmp_path):
    import numpy as np
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        def array(x,unit):
            b=io.BytesIO();np.save(b,np.array(x,dtype=float))
            return lab.import_stream(p,io.BytesIO(b.getvalue()),"arr.npy","array/v1","npy",ScientificMetadata(unit=unit))
        x=array([0,1,2,3],"s");y=array([0,2,4,6],"m")
        p1={"artifact_bindings":{"x":x.id,"y":y.id}}
        integral=run(lab,p,"trapezoid",p1,[x.id,y.id],approved=True)
        assert integral.status=="completed",integral.warnings
        a=lab.artifact(p,integral.outputs[0])
        assert a.metadata.unit=="s*m"
        assert loads(lab.read_artifact(p,a.id))["values"]["integral"]==9
        bad=run(lab,p,"residuals",{"artifact_bindings":{"candidate":x.id,"reference":y.id}},[x.id,y.id],approved=True)
        assert bad.status=="invalid" and not bad.outputs

def test_native_lock_and_unsupported_schema(tmp_path):
    path=tmp_path/"space Ω"
    with Workspace.open(path) as lab:
        p=lab.create_project("p")
        code="import sys;from aetherlab import Workspace,Conflict\ntry: Workspace.open(sys.argv[1])\nexcept Conflict:sys.exit(23)\nelse:sys.exit(0)"
        result=subprocess.run([sys.executable,"-c",code,str(path)],capture_output=True,timeout=20)
        assert result.returncode==23,result.stderr
    with sqlite3.connect(path/"catalog.sqlite") as db:db.execute("PRAGMA user_version=999")
    with pytest.raises(ValueError,match="unsupported workspace schema"):Workspace.open(path)
    with sqlite3.connect(path/"catalog.sqlite") as db:assert db.execute("PRAGMA user_version").fetchone()[0]==999

def test_cli_source_and_artifact_manifest_parity(tmp_path,monkeypatch,capsys):
    from aetherlab.cli import main
    path=tmp_path/"workspace Ω"
    source=tmp_path/"source Ω.dat";source.write_bytes(b"abc")
    def cli(*args):
        assert main(["--workspace",str(path),*args,"--json"])==0
        return json.loads(capsys.readouterr().out)
    p=cli("project","new","--title","Ω")
    a=cli("import",p["id"],str(source))
    diag=cli("diagnostic",p["id"])
    with Workspace.open(path) as lab:
        assert lab.artifact(p["id"],a["id"]).ref.raw_digest==a["ref"]["raw_digest"]
        assert lab.read_artifact(p["id"],a["id"])==b"abc"
        assert lab.record(p["id"],"diagnostic",diag["id"])["evidence"]=="observed"
        assert loads(lab.read_artifact(p["id"],diag["output"]))["value"]==6
    from types import SimpleNamespace
    monkeypatch.setattr(sys,"version_info",(3,10,0))
    assert main(["doctor"])!=0
    assert "unsupported_python" in capsys.readouterr().err

def test_inert_html_raster_and_reserved_source(tmp_path):
    from aetherlab.previews import preview
    from PIL import Image
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p").id
        for name in ("../escape","C:evil","CON.txt","nul","foo."):
            with pytest.raises(ValueError):lab.import_stream(p,io.BytesIO(b"a"),name)
        source=b"<script>fetch('https://example.invalid')</script>"
        a=lab.import_stream(p,io.BytesIO(source),"a.html",format="html")
        assert preview(lab,p,a.id)["text"]==source.decode()
        b=io.BytesIO();Image.new("1",(5000,5000)).save(b,format="PNG")
        a=lab.import_stream(p,io.BytesIO(b.getvalue()),"large.png",format="png")
        with pytest.raises(ValueError,match="pixel limit"):preview(lab,p,a.id)
