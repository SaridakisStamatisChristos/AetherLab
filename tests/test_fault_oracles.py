"""Crash recovery and independent graph/numerical oracles."""
import io
import itertools
import os
import random
import subprocess
import sys
import pytest
from aetherlab import Workspace
from aetherlab.catalog import reachable

@pytest.mark.parametrize("point",["after_stage","after_rename","before_commit","after_commit"])
def test_abrupt_import_exit(tmp_path,point):
    path=tmp_path/"crash workspace"
    with Workspace.open(path) as lab:
        p=lab.create_project("crash test").id
    code="""
import sys,os,io
from aetherlab import Workspace
with Workspace.open(sys.argv[1]) as lab:
    lab._fault=lambda point: os._exit(81) if point==sys.argv[3] else None
    lab.import_stream(sys.argv[2],io.BytesIO(b'original evidence'),'source.dat')
"""
    result=subprocess.run([sys.executable,"-c",code,str(path),p,point],capture_output=True,timeout=30)
    assert result.returncode==81,result.stderr
    with Workspace.open(path) as lab:
        arts=lab.list_artifacts(p)
        assert lab.recovery()["database"]=="ok"
        if point=="after_commit":
            assert len(arts)==1
            assert lab.read_artifact(p,arts[0].id)==b"original evidence"
        else:
            assert not arts
        assert all(x["integrity"]=="verified" for x in lab.recovery()["findings"])

def test_report_publication_rollback(tmp_path,monkeypatch):
    from aetherlab.reports import build
    with Workspace.open(tmp_path) as lab:
        p=lab.create_project("report").id
        original=lab.put_record
        def fail(project,kind,id,body):
            if kind=="report":raise RuntimeError("injected final publication failure")
            return original(project,kind,id,body)
        monkeypatch.setattr(lab,"put_record",fail)
        with pytest.raises(RuntimeError):build(lab,p,"atomic report",[{"kind":"question","text":"evidence"}])
        assert lab.list_artifacts(p)==[]
        assert lab.records(p,"report")==[]
        assert lab.recovery()["orphans"]

def test_all_four_vertex_directed_graphs():
    nodes=range(4)
    edges=list(itertools.permutations(nodes,2))
    orders=list(itertools.permutations(nodes))
    dags=0
    for mask in range(1<<len(edges)):
        graph=[e for i,e in enumerate(edges) if mask>>i&1]
        # Independent oracle: existence of a total topological order.
        expected=any(all(order.index(a)<order.index(b) for a,b in graph) for order in orders)
        adjacency={v:set() for v in nodes}
        admitted=True
        for a,b in graph:
            if a==b or a in reachable(adjacency,b):
                admitted=False;break
            adjacency[a].add(b)
        assert admitted==expected
        dags+=admitted
    assert dags==543

def test_seeded_reachability():
    rng=random.Random(741)
    for _ in range(100):
        n=rng.randrange(2,30)
        adj={v:set() for v in range(n)}
        for a in range(n):
            for b in range(a+1,n):
                if rng.random()<.14:adj[a].add(b)
        for start in range(n):
            # Independent iterative fixed-point closure.
            expected=set(adj[start])
            while True:
                after=expected|{b for a in expected for b in adj[a]}
                if after==expected:break
                expected=after
            assert reachable(adj,start)==expected
