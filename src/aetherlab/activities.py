"""Fixed, reviewed reference operations; explicit approval and supervised worker."""
import io
import math
import multiprocessing as mp
import platform
import time
from .canonical import canonical, loads
from .contracts import ActivityRun, ScientificMetadata
from .workspace import uid, now, serialized
from .previews import numeric_array

REGISTRY={
    "summary":"Finite descriptive statistics; explicit missing policy",
    "column_summary":"Declared column selection and missing counts",
    "least_squares":"Linear least squares, intercept and rank diagnostic",
    "trapezoid":"Strictly increasing axis, trapezoid integral",
    "normal_sample":"Seeded PCG64 standard normal diagnostic",
    "residuals":"Candidate minus reference, equal shapes",
}

def _vector(values,allow_missing=False):
    import numpy as np
    if not isinstance(values,list) or not 1<=len(values)<=1_000_000: raise ValueError("nonempty bounded vector required")
    if any(type(x) not in (int,float) and not (allow_missing and x is None) for x in values):
        raise ValueError("invalid numeric value")
    if any(type(x) is int and abs(x)>2**53 for x in values):raise ValueError("integer exceeds exact floating reference range")
    vals=np.asarray([x for x in values if x is not None],dtype=float)
    if not vals.size or not np.isfinite(vals).all(): raise ValueError("finite observations required")
    return vals

def compute(operation,parameters):
    """Pure numerical computation used only by the fixed worker."""
    import numpy as np
    from scipy import integrate
    p=parameters
    allowed={
        "summary":{"values","missing_policy"},
        "column_summary":{"rows","column","missing_policy"},
        "least_squares":{"x","y","intercept"},
        "trapezoid":{"x","y"},
        "normal_sample":{"seed","n"},
        "residuals":{"candidate","reference"},
    }
    if operation not in allowed or set(p)-allowed[operation]: raise ValueError("unknown operation or parameter")
    with np.errstate(over="raise",invalid="raise",divide="raise"):
        if operation in ("summary","column_summary"):
            if operation=="column_summary":
                rows=p["rows"]; column=p["column"]
                if not isinstance(rows,list) or not isinstance(column,str) or len(rows)>100000: raise ValueError("table bounds")
                values=[row[column] for row in rows]
            else: values=p["values"]
            policy=p.get("missing_policy","reject")
            if policy not in ("reject","omit"): raise ValueError("unknown missing policy")
            a=_vector(values,policy=="omit")
            result=dict(n=int(a.size),missing=len(values)-int(a.size),sum=float(a.sum()),mean=float(a.mean()),sample_variance=float(a.var(ddof=1)) if a.size>1 else None,population_variance=float(a.var()),min=float(a.min()),max=float(a.max()))
        elif operation=="least_squares":
            y=_vector(p["y"])
            x=p["x"]
            if not isinstance(x,list) or len(x)!=len(y) or len(x)>100000: raise ValueError("design shape")
            if x and isinstance(x[0],list):
                if not 1<=len(x[0])<=128 or any(not isinstance(row,list) or len(row)!=len(x[0]) for row in x): raise ValueError("ragged design")
                if len(x)*len(x[0])>1_000_000: raise ValueError("design limit")
                a=np.asarray([_vector(row) for row in x])
            else: a=_vector(x).reshape(-1,1)
            intercept=p.get("intercept",True)
            if type(intercept) is not bool: raise ValueError("invalid intercept")
            if intercept:a=np.column_stack([np.ones(len(y)),a])
            coef,_,rank,_=np.linalg.lstsq(a,y,rcond=None)
            if rank!=a.shape[1]: raise ValueError("rank-deficient design: coefficients not identified")
            residual=y-a@coef
            result=dict(coefficients=coef.tolist(),rank=int(rank),residuals=residual.tolist(),sse=float(residual@residual),causal_claim=False)
        elif operation=="trapezoid":
            x,y=_vector(p["x"]),_vector(p["y"])
            if x.shape!=y.shape or x.size<2 or not (x[1:]>x[:-1]).all(): raise ValueError("strictly increasing matching axis required")
            result={"integral":float(integrate.trapezoid(y,x)),"axis_unit":None,"value_unit":None}
        elif operation=="normal_sample":
            seed,n=p["seed"],p["n"]
            if type(seed) is not int or not 0<=seed<2**64 or type(n) is not int or not 1<=n<=100000: raise ValueError("seed/sample bounds")
            a=np.random.Generator(np.random.PCG64(seed)).standard_normal(n)
            result={"values":a.tolist(),"seed":str(seed),"algorithm":"NumPy PCG64 standard_normal","numpy":np.__version__,"physical_data":False}
        else:
            a,b=_vector(p["candidate"]),_vector(p["reference"])
            if a.shape!=b.shape: raise ValueError("shape mismatch")
            result={"residuals":(a-b).tolist()}
    canonical(result)
    return result

def _worker(conn,operation,parameters):
    try:
        # Worker never imports project-selected modules or executes source data.
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            result=compute(operation,parameters)
        conn.send(("completed",result))
    except (ValueError,TypeError,KeyError,OverflowError,FloatingPointError) as exc:
        conn.send(("invalid",str(exc)))
    except Exception as exc:
        conn.send(("failed",f"{type(exc).__name__}: {exc}"))
    finally: conn.close()

@serialized
def run(lab,project,operation,parameters,inputs=None,approved=False,timeout=60,cancel=None):
    if approved is not True: raise ValueError("explicit approval required")
    if operation not in REGISTRY: raise ValueError("unsupported operation")
    if type(timeout) not in (int,float) or not 0<timeout<=60: raise ValueError("timeout bounds")
    inputs=list(inputs or [])
    params=loads(canonical(parameters))
    if not isinstance(params,dict):raise ValueError("parameters object required")
    # Inputs are explicit immutable, verified JSON or NPY; named parameter bindings.
    bindings=params.pop("artifact_bindings",{})
    if not isinstance(bindings,dict) or not all(isinstance(v,str) for v in bindings.values()) or set(bindings.values())!=set(inputs):
        raise ValueError("input bindings must match exact input refs")
    original=loads(canonical(parameters))
    id=uid(); started=now()
    env={"python":platform.python_version(),"platform":platform.platform()}
    import importlib.metadata as md
    for name in ("numpy","scipy","threadpoolctl"): env[name]=md.version(name)
    pending=ActivityRun(id=id,origin="local",activity=operation,activity_version="1",status="running",inputs=inputs,parameters=original,environment=env,seed=params.get("seed"),started_at=started,evidence="observed")
    lab.put_record(project,"attempt",id,pending.model_dump(mode="json"))
    status="failed"; result=None; warnings=[]; outputs=[];input_metadata={};output_unit=None
    try:
        for name,ref in bindings.items():
            art=lab.artifact(project,ref)
            if name in params: raise ValueError("ambiguous input binding")
            data=lab.read_artifact(project,ref)
            m=art.metadata
            input_metadata[name]={"unit":m.unit,"axes":m.axes,"quantity_kind":m.quantity_kind,"missingness":m.missingness,"metric":m.extension.get("metric"),"time_basis":m.extension.get("time_basis")}
            if art.ref.format=="npy": params[name]=numeric_array(data).tolist()
            elif art.ref.format=="json": params[name]=loads(data)
            else: raise ValueError("unsupported reference input format")
        if operation=="residuals" and input_metadata:
            if set(input_metadata)!={"candidate","reference"} or input_metadata["candidate"]!=input_metadata["reference"]:raise ValueError("incompatible residual input metadata; explicit matching contexts required")
            output_unit=input_metadata["reference"]["unit"]
        if operation=="trapezoid":
            xu=input_metadata.get("x",{}).get("unit");yu=input_metadata.get("y",{}).get("unit")
            if xu is not None and yu is not None:output_unit=xu+"*"+yu
        ctx=mp.get_context("spawn")
        recv,send=ctx.Pipe(duplex=False)
        worker=ctx.Process(target=_worker,args=(send,operation,params))
        try:
            worker.start();send.close();deadline=time.monotonic()+timeout
            while True:
                if cancel and cancel():
                    status="cancelled";warnings=["cancelled by user"];break
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    status="failed";warnings=["worker timeout"];break
                if recv.poll(min(0.05,remaining)):
                    if time.monotonic()>=deadline:
                        status="failed";warnings=["worker timeout"];break
                    try: status,result=recv.recv()
                    except EOFError: status="failed";warnings=["worker exited without result"]
                    break
                if time.monotonic()>=deadline:
                    status="failed";warnings=["worker timeout"];break
                if not worker.is_alive():
                    status="failed";warnings=["worker exited without result"];break
        finally:
            recv.close();send.close()
            if worker.pid is not None:
                worker.join(0.2)
                if worker.is_alive(): worker.terminate();worker.join(2)
                if worker.is_alive(): worker.kill();worker.join(2)
                if worker.is_alive(): raise RuntimeError("worker cleanup failed")
                worker.close()
        if status=="completed":
            if operation=="trapezoid":
                result["axis_unit"]=input_metadata.get("x",{}).get("unit")
                result["value_unit"]=input_metadata.get("y",{}).get("unit")
                result["integral_unit"]=output_unit
            data=canonical({"schema":"reference-result/v1","operation":operation,"values":result})
        elif result is not None: warnings.append(str(result))
    except (KeyError,ValueError,OSError,RuntimeError) as exc:
        status="integrity_error" if "integrity" in str(exc) else "blocked" if isinstance(exc,KeyError) else "invalid" if isinstance(exc,ValueError) else "failed";warnings.append(str(exc))
    def final_record():
        return ActivityRun(id=id,origin="local",activity=operation,activity_version="1",status=status,inputs=inputs,outputs=outputs,parameters=original,environment=env,seed=pending.seed,started_at=started,finished_at=now(),warnings=warnings,evidence="observed")
    # Output publication, lineage and terminal ledger record commit together.
    try:
        from .catalog import add_edge
        with lab.transaction():
            lab._put(project,"node",id,{"id":id,"kind":"activity","label":operation,"external":False})
            if status=="completed":
                output=lab.import_stream(project,io.BytesIO(data),"reference-result.json","reference-result/v1","json",ScientificMetadata(title=operation,unit=output_unit,extension={"input_context":input_metadata} if input_metadata else {}))
                outputs=[output.id]
                for ref in dict.fromkeys(inputs+outputs):
                    existing=lab.db.execute("SELECT body FROM records WHERE project=? AND kind='node' AND id=?",(project,ref)).fetchone()
                    if not existing:lab._put(project,"node",ref,{"id":ref,"kind":"entity","label":ref[:12],"external":False})
                for ref in dict.fromkeys(inputs):
                    add_edge(lab,project,{"source":ref,"target":id,"relation":"derives","evidence":"observed"})
                add_edge(lab,project,{"source":id,"target":output.id,"relation":"derives","evidence":"observed"})
            final=final_record()
            lab._put(project,"run",id,final.model_dump(mode="json"))
    except (ValueError,KeyError,OSError) as exc:
        status="failed";outputs=[];warnings.append("publication failed: "+str(exc))
        final=final_record();lab.put_record(project,"run",id,final.model_dump(mode="json"))
    return final

@serialized
def reconcile_interrupted(lab,project):
    """Call only while owning the workspace and no active reference worker."""
    completed={r["id"] for r in lab.records(project,"run")}
    ids=[]
    for r in lab.records(project,"attempt"):
        if r["id"] not in completed and r["evidence"]=="observed":
            r.update(status="interrupted",finished_at=now(),warnings=["no committed terminal record"])
            final=ActivityRun.model_validate(r)
            lab.put_record(project,"run",final.id,final.model_dump(mode="json"));ids.append(final.id)
    return ids

@serialized
def rerun(lab,project,id,approved=False,cancel=None):
    r=ActivityRun.model_validate(lab.record(project,"run",id))
    if r.evidence!="observed" or r.activity not in REGISTRY: raise ValueError("external rerun unsupported")
    q=run(lab,project,r.activity,r.parameters,r.inputs,approved,cancel=cancel)
    from .comparison import compare_artifacts
    comparisons=[]
    for a,b in zip(q.outputs,r.outputs):comparisons.append(compare_artifacts(lab,project,a,b).model_dump(mode="json"))
    lab.put_record(project,"rerun",q.id,{"id":q.id,"original":id,"environment_changed":q.environment!=r.environment,"comparisons":comparisons,"independent_replication":False})
    return q
