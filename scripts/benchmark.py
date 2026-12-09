"""Fixed specification workloads; synthetic inputs; no external dependencies."""
import base64
import csv
import hashlib
import io
import json
import math
import os
import platform
import random
import statistics
import sys
import tempfile
import time
import tracemalloc
import traceback
from pathlib import Path
from importlib.metadata import version
from aetherlab import Workspace,ScientificMetadata
from aetherlab.contracts import ArtifactRef,ArtifactVersion,ImportReceipt,ProvenanceEdge
from aetherlab.canonical import digest,loads
from aetherlab.workspace import uid,now
from aetherlab import catalog,activities,bundles,recovery,reports,research
from aetherlab.previews import preview
from aetherlab.exports import normalize_csv

SEED=741
DEPS=("pydantic","numpy","scipy","pyarrow","matplotlib","pillow","threadpoolctl")
def disk(root):return sum(x.stat().st_size for x in root.rglob("*") if x.is_file())
def timed(fn):
    start=time.perf_counter();value=fn();return time.perf_counter()-start,value

def dataset(lab,p,n,unique,size):
    # Synthetic validated fixture setup. Actual imports for unique payloads,
    # bulk seed immutable semantic records to exclude fixture generation from other workloads.
    rng=random.Random(SEED);raw=[]
    with lab.transaction():
        for i in range(unique):
            data=rng.randbytes(size)
            raw.append(lab.import_stream(p,io.BytesIO(data),f"blob{i}.dat",metadata=ScientificMetadata(title=f"record {i} group{i%20}")))
        result=list(raw)
        for i in range(unique,n):
            a=raw[i%unique];m=ScientificMetadata(title=f"record {i} group{i%20}")
            ref=ArtifactRef(format=a.ref.format,declared_schema=a.ref.declared_schema,raw_digest=a.ref.raw_digest,metadata_digest=digest(m.bytes()))
            a=ArtifactVersion(ref=ref,metadata=m,size=a.size)
            lab.db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?)",(p,a.id,a.ref.raw_digest,a.size,a.bytes()))
            r=ImportReceipt(id=uid(),project_id=p,artifact_id=a.id,source=f"fixture{i}.dat",imported_at=now())
            lab.db.execute("INSERT INTO receipts VALUES (?,?,?,?)",(r.id,p,a.id,r.bytes()))
            result.append(a)
    return result

def w1(root):
    rng=random.Random(SEED);payload=[rng.randbytes(65536) for _ in range(100)]
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W1").id
        def run():
            with lab.transaction():
                return [lab.import_stream(p,io.BytesIO(payload[i%100]),f"fixture{i}.dat",metadata=ScientificMetadata(title=f"record {i%1000}")) for i in range(1100)]
        sec,arts=timed(run)
        assert len(lab.list_artifacts(p))==1000
        assert len(list(lab.blobs.iterdir()))==100
        assert lab.db.execute("SELECT count(*) FROM receipts").fetchone()[0]==1100
        assert all(a.ref.raw_digest==hashlib.sha256(payload[i%100]).hexdigest() for i,a in enumerate(arts))
        return sec,{"records":1000,"unique_blobs":100,"receipts":1100}

def w2(root):
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W2").id;arts=dataset(lab,p,10000,1,1)
        queries=[f"group{i}" for i in range(20)]
        oracle={q:sorted(a.id for a in arts if q in a.metadata.title.split()) for q in queries}
        def run():
            rows=[]
            for q in queries:
                page=catalog.search(lab,p,q,limit=50)
                second=catalog.search(lab,p,q,after=page["next"],snapshot=page["snapshot"],limit=50)
                rows.append([x["id"] for x in page["items"]+second["items"]])
            return rows
        assert run()==[oracle[q][:100] for q in queries]
        sec,actual=timed(run)
        assert actual==[oracle[q][:100] for q in queries]
        return sec,{"records":10000,"queries":20,"pages_per_query":2,"page_size":50}

def w3(root):
    rng=random.Random(SEED);n=5000
    pairs={(i,i+1) for i in range(n-1)}
    while len(pairs)<10000:
        a,b=sorted(rng.sample(range(n),2));pairs.add((a,b))
    nodes=[f"n{i}" for i in range(n)]
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W3").id
        with lab.transaction():
            for node in nodes:lab._put(p,"node",node,{"id":node,"kind":"external","label":node,"external":True})
            for a,b in sorted(pairs):
                e=ProvenanceEdge(source=nodes[a],target=nodes[b],relation="derives",evidence="user_declared")
                lab.db.execute("INSERT INTO edges VALUES (?,?,?,?,?)",(p,e.source,e.target,e.relation,e.bytes()))
        queries=[(rng.randrange(n),i%2==0) for i in range(20)]
        # Consecutive chain makes every earlier/later node reachable; independent closed-form oracle.
        expected=[sorted(nodes[:i] if reverse else nodes[i+1:]) for i,reverse in queries]
        def run():return [catalog.lineage(lab,p,nodes[i],reverse) for i,reverse in queries]
        assert run()==expected
        sec,actual=timed(run);assert actual==expected
        try:catalog.add_edge(lab,p,{"source":nodes[-1],"target":nodes[0],"relation":"derives","evidence":"user_declared"})
        except ValueError:pass
        else:raise AssertionError("cycle admitted")
        return sec,{"nodes":n,"edges":len(pairs),"queries":20}

def w4(root):
    buf=io.StringIO();writer=csv.writer(buf);names=["id","dec","name","flag","i","j","k","l"];writer.writerow(names)
    for i in range(100000):writer.writerow([9007199254740993+i,"NA" if i%10==0 else f"{i}.25",f"s{i%9}","true" if i%2 else "false",i,-i,i+1,i+2])
    raw=buf.getvalue().encode()
    spec={"columns":[{"name":n,"kind":k,**({"null_token":"NA"} if n=="dec" else {})} for n,k in zip(names,["int64","decimal","string","bool","int64","int64","int64","int64"])]}
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W4").id;a=lab.import_stream(p,io.BytesIO(raw),"table.csv","table/v1","csv")
        sec,b=timed(lambda:normalize_csv(lab,p,a.id,spec))
        import pyarrow as pa
        t=pa.ipc.open_file(pa.BufferReader(lab.read_artifact(p,b.id))).read_all()
        assert t.num_rows==100000 and t.num_columns==8 and t["dec"].null_count==10000
        assert t["id"][0].as_py()==9007199254740993 and str(t["dec"][1].as_py())=="1.25"
        assert lab.read_artifact(p,a.id)==raw
        return sec,{"rows":100000,"columns":8,"nulls":10000,"source_sha256":digest(raw)}

def w5(root):
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W5").id
        x=list(range(100))
        jobs=[]
        for i in range(20):
            if i%3==0:jobs.append(("least_squares",{"x":x,"y":[2*v+i for v in x]}))
            elif i%3==1:jobs.append(("summary",{"values":[v+i for v in x]}))
            else:jobs.append(("trapezoid",{"x":x,"y":[2*v for v in x]}))
        # Preflight the same pure reference operation against closed form.
        def oracle(op,params,out):
            if op=="least_squares":assert abs(out["coefficients"][1]-2)<1e-10 and abs(out["coefficients"][0]-params["y"][0])<1e-10
            elif op=="summary":assert abs(out["mean"]-statistics.mean(params["values"]))<1e-10
            else:assert abs(out["integral"]-99**2)<1e-10
        for op,params in jobs:oracle(op,params,activities.compute(op,params))
        sec,runs=timed(lambda:[activities.run(lab,p,op,params,approved=True) for op,params in jobs])
        for (op,params),run in zip(jobs,runs):
            assert run.status=="completed",run
            oracle(op,params,loads(lab.read_artifact(p,run.outputs[0]))["values"])
        return sec,{"runs":20,"failures":0,"worker":"spawn; threadpool limit 1"}

def w6(root):
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W6").id;arts=dataset(lab,p,1000,100,1024**2)
        def run():
            path=root/"project.zip";m=bundles.export(lab,p,path)
            assert bundles.verify(path)["status"]=="verified_integrity"
            with Workspace.open(root/"fresh") as fresh:
                q=bundles.import_bundle(fresh,path)
                assert {a.id for a in fresh.list_artifacts(q.id)}=={a.id for a in arts}
                assert all(x["integrity"]=="verified" for x in fresh.recovery()["findings"])
            return m
        sec,m=timed(run)
        return sec,{"records":1000,"unique_blobs":100,"bytes_per_blob":1024**2,"members":len(m["files"])}

def w7(root):
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W7");arts=dataset(lab,p.id,2000,100,1024**2)
        q=lab.edit_project(p.id,p.revision,"W7 revised")
        path=root/"backup.zip"
        def run():
            recovery.backup(lab,path);recovery.restore(path,root/"restored")
            with Workspace.open(root/"restored") as fresh:
                assert fresh.project(p.id)==q
                assert fresh.db.execute("SELECT count(*) FROM revisions").fetchone()[0]==2
                assert {a.id for a in fresh.list_artifacts(p.id)}=={a.id for a in arts}
                assert all(x["integrity"]=="verified" for x in fresh.recovery()["findings"])
        sec,_=timed(run)
        return sec,{"records":2000,"unique_bytes":100*1024**2,"project_revisions":2}

def w8(root):
    with Workspace.open(root/"lab") as lab:
        p=lab.create_project("W8");pro=lab.save_protocol(p.id,p.revision,"Synthetic comparison",frozen=True)
        for i in range(100):research.observe(lab,p.id,{"id":f"o{i}","protocol":pro.id,"logical_unit":f"s{i}","value":i})
        claim=research.add_claim(lab,p.id,{"id":"claim","statement":"Synthetic context only","protocol":pro.id,"links":[{"target":f"o{i}","relation":"context"} for i in range(100)]})
        sections=[{"kind":"question","text":"Synthetic comparison"},{"kind":"methods","text":"Generated line series"},{"kind":"claim","ref":claim.id},{"kind":"limitations","text":"Not scientific validation"},{"kind":"bibliography","text":"Synthetic fixture"}]
        for i in range(10):
            a=reports.plot_series(lab,p.id,[0,1,2],[i,i+2,i+4],"s","m",f"Series {i}")
            sections.append({"kind":"figure","ref":a.id})
        for i in range(5):
            a=lab.import_stream(p.id,io.BytesIO(f"v\n{i}\n{i+1}\n".encode()),f"table{i}.csv","table/v1","csv",ScientificMetadata(extension={"table_spec":{"columns":[{"name":"v","kind":"int64"}]}}))
            sections.append({"kind":"table","ref":a.id})
        assert len(sections)==20 and len(research.claim_findings(lab,p.id,claim.id))==100
        sec,result=timed(lambda:reports.build(lab,p.id,"W8",sections))
        data=lab.read_artifact(p.id,result["html"]);assert data.count(b"<section>")==20 and data.count(b"<img")==10
        assert result["refs"]==[s["ref"] for s in sections if "ref" in s]
        assert b"o99" in data and b"row_count" in data
        return sec,{"sections":20,"plots":10,"tables":5,"linked_observations":100,"html_sha256":digest(data)}

def main():
    report={"schema":"benchmark/v1","revision":os.environ.get("GITHUB_SHA","unrecorded"),"seed":SEED,"python":sys.version,"os":platform.platform(),"cpu":platform.processor(),"logical_cpus":os.cpu_count(),"dependencies":{k:version(k) for k in DEPS},"thread_settings":{"OPENBLAS_NUM_THREADS":os.environ.get("OPENBLAS_NUM_THREADS"),"OMP_NUM_THREADS":os.environ.get("OMP_NUM_THREADS")},"measurement":"perf_counter seconds; fresh workspace per repeat; peak process RSS (Linux high-water, cumulative), setup excluded where indicated; no cache flush; semantic assertions before and/or after measured operation","workloads":{}}
    if sys.platform=="linux":
        try:
            cpuinfo=Path("/proc/cpuinfo").read_text()
            report["cpu"]=next(line.split(":",1)[1].strip() for line in cpuinfo.splitlines() if line.startswith("model name"))
            report["memory_total_kib"]=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")))
        except (OSError,StopIteration,ValueError):pass
    try:
        import resource
        def peak():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report["rss_unit"]="KiB on Linux"
    except ImportError:
        def peak():return None
        report["rss_unit"]="unavailable"
    for idx,fn in enumerate((w1,w2,w3,w4,w5,w6,w7,w8),1):
        observations=[]
        for repeat in range(3):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                try:
                    sec,details=fn(root);row={"repeat":repeat+1,"seconds":sec,"status":"pass","checks":details,"disk_bytes":disk(root),"peak_rss":peak()}
                except Exception as exc:
                    row={"repeat":repeat+1,"status":"fail","error":repr(exc),"traceback":traceback.format_exc(),"disk_bytes":disk(root),"peak_rss":peak()}
                observations.append(row)
                print("WORKLOAD",idx,json.dumps(row,ensure_ascii=True),flush=True)
        times=[r["seconds"] for r in observations if r["status"]=="pass"]
        report["workloads"][f"W{idx}"]={"observations":observations,"median":statistics.median(times) if times else None,"range":[min(times),max(times)] if times else None}
    out=Path("benchmark-results.json");out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("BENCHMARK_JSON:"+json.dumps(report,separators=(",",":"),ensure_ascii=True),flush=True)
    # Actual Matplotlib output from fixed synthetic reference series.
    with tempfile.TemporaryDirectory() as d, Workspace.open(Path(d)/"lab") as lab:
        p=lab.create_project("Synthetic calibration").id
        x=[0,1,2,3,4];y=[1,3,5,7,9]
        fit=activities.compute("least_squares",{"x":x,"y":y})
        assert all(abs(a-b)<1e-10 for a,b in zip(fit["coefficients"],[1,2]))
        a=reports.plot_series(lab,p,x,y,"s","m","Synthetic calibration: y = 1 + 2x")
        data=lab.read_artifact(p,a.id)
        Path("calibration.png").write_bytes(data)
        print("ASSET:calibration.png:"+digest(data)+":"+base64.b64encode(data).decode(),flush=True)
    return 0 if all(r["status"]=="pass" for w in report["workloads"].values() for r in w["observations"]) else 1

if __name__=="__main__":raise SystemExit(main())
