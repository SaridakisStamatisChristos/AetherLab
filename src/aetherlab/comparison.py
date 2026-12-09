"""Explicit comparison; no inference of replication or scientific validity."""
from decimal import Decimal, localcontext
import math
from .contracts import ComparisonPolicy, ComparisonRecord

def compare(candidate,reference,policy=None,*,candidate_context=None,reference_context=None):
    p=policy or ComparisonPolicy()
    if not isinstance(p,ComparisonPolicy): p=ComparisonPolicy.model_validate(p)
    def result(outcome,**kw): return ComparisonRecord(outcome=outcome,policy=p,**kw)
    if candidate is None or reference is None: return result("missing")
    if candidate_context!=reference_context: return result("incomparable",reason="unit, axis, mask or metric context differs")
    if not isinstance(candidate,list) or not isinstance(reference,list) or len(candidate)!=len(reference) or len(candidate)>1_000_000:
        return result("incomparable",reason="shape or bounds")
    failures=[];max_abs=Decimal(0);max_rel=Decimal(0);undefined=False;exact=True
    with localcontext() as ctx:
        ctx.prec=1200
        atol=Decimal.from_float(p.atol);rtol=Decimal.from_float(p.rtol)
        for i,(a,b) in enumerate(zip(candidate,reference)):
            if (a is None)!=(b is None):return result("incomparable",reason="missingness differs")
            if a is None:continue
            if type(a) not in (int,float) or type(b) not in (int,float) or type(a)!=type(b):
                return result("incomparable",reason="numeric type differs or unsupported")
            if type(a) is float and (not math.isfinite(a) or not math.isfinite(b)):return result("incomparable",reason="nonfinite")
            da,db=Decimal(a),Decimal(b);d=abs(da-db);max_abs=max(max_abs,d)
            if db: max_rel=max(max_rel,d/abs(db))
            elif d:undefined=True
            if type(a) is float and a==b==0 and math.copysign(1,a)!=math.copysign(1,b):exact=False
            if d:exact=False
            if (type(a) is int and a!=b) or (type(a) is float and d>atol+rtol*abs(db)):failures.append(i)
    return result("mismatch" if failures else "semantic_match" if exact else "within_tolerance",failing_indices=failures,max_absolute=str(max_abs),max_relative=None if undefined else str(max_rel))

def compare_artifacts(lab,project,candidate,reference,policy=None):
    p=policy or ComparisonPolicy()
    if not isinstance(p,ComparisonPolicy):p=ComparisonPolicy.model_validate(p)
    try:a,b=lab.artifact(project,candidate),lab.artifact(project,reference)
    except KeyError:return ComparisonRecord(outcome="missing",policy=p,reason="artifact reference unavailable")
    if any(lab.verify_artifact(x.ref).integrity!="verified" for x in (a,b)):
        return ComparisonRecord(outcome="missing",policy=p,reason="artifact missing or corrupt")
    if a.id==b.id:return ComparisonRecord(outcome="exact_bytes",policy=p)
    if a.ref.format!=b.ref.format or a.ref.declared_schema!=b.ref.declared_schema or a.metadata.unit!=b.metadata.unit or a.metadata.axes!=b.metadata.axes or a.metadata.quantity_kind!=b.metadata.quantity_kind or a.metadata.missingness!=b.metadata.missingness or any(a.metadata.extension.get(k)!=b.metadata.extension.get(k) for k in ("metric","table_spec","time_basis")):
        return ComparisonRecord(outcome="incomparable",policy=p,reason="scientific metadata differs")
    if a.ref.raw_digest==b.ref.raw_digest:return ComparisonRecord(outcome="exact_bytes",policy=p)
    from .canonical import canonical,loads
    if a.ref.format==b.ref.format=="json":
        try:
            if canonical(loads(lab.read_artifact(project,candidate)))==canonical(loads(lab.read_artifact(project,reference))):return ComparisonRecord(outcome="semantic_match",policy=p)
        except ValueError:return ComparisonRecord(outcome="incomparable",policy=p,reason="invalid canonical JSON")
    from .previews import numeric_array
    if a.ref.format==b.ref.format=="npy":
        aa=numeric_array(lab.read_artifact(project,candidate));bb=numeric_array(lab.read_artifact(project,reference))
        if aa.shape!=bb.shape or aa.dtype!=bb.dtype:return ComparisonRecord(outcome="incomparable",policy=p,reason="shape or dtype")
        return compare(aa.ravel().tolist(),bb.ravel().tolist(),p)
    return ComparisonRecord(outcome="incomparable",policy=p,reason="no admitted numerical comparator")
