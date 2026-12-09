import io
import pytest
from aetherlab import Workspace,ScientificMetadata
from aetherlab.exports import normalize_csv
from aetherlab.previews import preview
from aetherlab.catalog import lineage,search,collection,resolve_collection,revise_metadata

def test_explicit_arrow_normalization(tmp_path):
    import pyarrow as pa
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        source=b"id,value,note\n9007199254740993,1.25,hi\n9007199254740994,NA,\n"
        spec={"columns":[{"name":"id","kind":"int64"},{"name":"value","kind":"decimal","null_token":"NA"},{"name":"note","kind":"string"}]}
        a=lab.import_stream(p.id,io.BytesIO(source),"table.csv","table/v1","csv")
        b=normalize_csv(lab,p.id,a.id,spec)
        assert lab.read_artifact(p.id,a.id)==source
        t=pa.ipc.open_file(pa.BufferReader(lab.read_artifact(p.id,b.id))).read_all()
        assert t["id"].to_pylist()==[9007199254740993,9007199254740994]
        assert str(t["value"][0].as_py())=="1.25" and t["value"][1].as_py() is None
        assert t["note"][1].as_py()==""
        assert a.id in lineage(lab,p.id,b.id,True)
        assert preview(lab,p.id,b.id)["row_count"]==2

def test_snapshot_and_collections(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        arts=[lab.import_stream(p.id,io.BytesIO(bytes([i])),str(i),metadata=ScientificMetadata(title="α")) for i in range(3)]
        first=search(lab,p.id,"α",limit=1)
        pinned=collection(lab,p.id,"pinned",[arts[0].id])
        following=collection(lab,p.id,"follow",[arts[0].id],mode="follow_head")
        new=revise_metadata(lab,p.id,arts[0].id,{"title":"new"})
        last=search(lab,p.id,"α",after=first["next"],snapshot=first["snapshot"],limit=5)
        assert {x["id"] for x in first["items"]+last["items"]}=={a.id for a in arts}
        assert resolve_collection(lab,p.id,pinned["id"])["members"]==[arts[0].id]
        assert resolve_collection(lab,p.id,following["id"])["resolved"]==[new.id]

def test_orphan_dry_run_and_history(tmp_path):
    from aetherlab.canonical import digest
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p");a=lab.import_stream(p.id,io.BytesIO(b"root"),"root")
        h=digest(b"orphan");(lab.blobs/h).write_bytes(b"orphan")
        assert lab.gc()["orphans"]==[h] and (lab.blobs/h).exists()
        assert lab.gc(True)["removed"]==[h]
        assert lab.read_artifact(p.id,a.id)==b"root"
