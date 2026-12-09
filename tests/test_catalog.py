import io
import pytest
import numpy as np
from aetherlab import Workspace, ScientificMetadata
from aetherlab.previews import csv_table,TableSpec,numeric_array,preview
from aetherlab.catalog import node,add_edge,lineage,search,revise_metadata

def test_exact_csv():
    data='\ufeffid,value,note\n9007199254740993,1.25,"a,b"\n9007199254740994,NA,""\n9007199254740995,-2.50,NULL\n'.encode()
    spec=TableSpec.model_validate({"columns":[{"name":"id","kind":"int64"},{"name":"value","kind":"decimal","null_token":"NA"},{"name":"note","kind":"string"}]})
    r=csv_table(data,spec)
    assert r["rows"][0]["cells"]==[{"int64":"9007199254740993"},{"decimal":"1.25","scale":2},"a,b"]
    assert r["rows"][1]["cells"][1:] == [None,""]
    assert r["rows"][2]["cells"][2]=="NULL"
    assert r["null_counts"]==[0,1,0]

def test_inert_notebook(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        a=lab.import_stream(p.id,io.BytesIO(b'{"cells":[{"cell_type":"code","source":"open(\\"marker\\",\\"w\\")"}]}'),"n.ipynb",format="ipynb")
        assert preview(lab,p.id,a.id)["executed"] is False
        assert not (tmp_path/"marker").exists()

def test_array():
    b=io.BytesIO();np.save(b,np.array([1,2,3]))
    assert numeric_array(b.getvalue()).tolist()==[1,2,3]
    b=io.BytesIO();np.save(b,np.array([object()]))
    with pytest.raises(ValueError):numeric_array(b.getvalue())

def test_metadata_graph(tmp_path):
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("p")
        a=lab.import_stream(p.id,io.BytesIO(b"a"),"a",metadata=ScientificMetadata(title="α research",unit="m"))
        b=revise_metadata(lab,p.id,a.id,{"title":"new","unit":"cm"})
        assert a.id!=b.id and a.ref.raw_digest==b.ref.raw_digest
        assert search(lab,p.id,"α")["items"][0]["id"]==a.id
        node(lab,p.id,a.id,"entity","raw");node(lab,p.id,"act","activity","normalize");node(lab,p.id,b.id,"entity","clean")
        def e(s,t,r="derives"):return {"source":s,"target":t,"relation":r,"evidence":"user_declared"}
        add_edge(lab,p.id,e(a.id,"act"));add_edge(lab,p.id,e("act",b.id))
        assert set(lineage(lab,p.id,b.id,True))=={a.id,"act"}
        with pytest.raises(ValueError):add_edge(lab,p.id,e(b.id,"act"))
        add_edge(lab,p.id,e(a.id,b.id,"cites"));add_edge(lab,p.id,e(b.id,a.id,"cites"))
