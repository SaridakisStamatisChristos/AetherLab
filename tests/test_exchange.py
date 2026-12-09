import io
import zipfile
import pytest
from aetherlab import Workspace
from aetherlab.capabilities import register,catalog,discover
from aetherlab.bundles import export,verify,import_bundle
from aetherlab.recovery import backup,restore,revision_diff
from aetherlab.reports import build,plot_series
from aetherlab.canonical import canonical

def test_descriptors(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        d={"namespace":"synthetic","id":"demo","version":"1","input_schemas":["array/v1"],"output_schemas":["scalar/v1"]}
        register(lab,p.id,canonical(d));register(lab,p.id,canonical(d))
        assert len(catalog(lab,p.id))==1 and not catalog(lab,p.id)[0]["runnable"]
        with pytest.raises(ValueError):register(lab,p.id,canonical({**d,"command":"sh"}))
        register(lab,p.id,canonical({**d,"documentation":"https://example.invalid"}))
        assert all(x["state"]=="conflict" for x in catalog(lab,p.id))

def test_report_bundle_restore(tmp_path):
    with Workspace.open(tmp_path/"lab") as lab:
        p=lab.create_project("p")
        old=p.revision;p=lab.edit_project(p.id,p.revision,"new")
        assert revision_diff(lab,p.id,old,p.revision)=={"title":{"before":"p","after":"new"}}
        a=lab.import_stream(p.id,io.BytesIO(b"abc"),"a")
        protocol=lab.save_protocol(p.id,p.revision,"question",frozen=True)
        plot=plot_series(lab,p.id,[0,1,2],[1,3,5],"s","m")
        report=build(lab,p.id,"<unsafe>",[{"kind":"figure","ref":plot.id},{"kind":"limitations","text":"<script>alert(1)</script>"}])
        html=lab.read_artifact(p.id,report["html"])
        assert b"<script>" not in html and b"&lt;script&gt;" in html
        path=tmp_path/"project.zip";export(lab,p.id,path)
        assert verify(path)["status"]=="verified_integrity"
        new=import_bundle(lab,path)
        assert new.id!=p.id and lab.read_artifact(new.id,a.id)==b"abc"
        assert lab.read_artifact(new.id,report["html"])==html
        backup(lab,tmp_path/"backup.zip")
    restore(tmp_path/"backup.zip",tmp_path/"restored")
    with Workspace.open(tmp_path/"restored") as lab:
        assert lab.project(p.id).title=="new"

def test_archive_attack(tmp_path):
    path=tmp_path/"bad.zip"
    with zipfile.ZipFile(path,"w") as z:z.writestr("../escape","bad")
    assert verify(path)["status"]!="verified_integrity"
    assert not (tmp_path/"escape").exists()
