"""Protocol observations, external run intake, claims and local review."""
import io
from .canonical import canonical, loads, digest
from .contracts import ActivityRun, Observation, Claim, ProtocolRevision, ScientificMetadata
from .workspace import uid, now, Conflict

def protocol(lab,project,id):
    row=lab.db.execute("SELECT body FROM protocols WHERE project=? AND id=?",(project,id)).fetchone()
    if row is None:raise KeyError("protocol revision not found")
    return ProtocolRevision.model_validate(loads(row[0]))

def observe(lab,project,data):
    o=Observation.model_validate(data)
    p=protocol(lab,project,o.protocol)
    if o.value is None and not o.missing_reason:raise ValueError("missing reason required")
    if o.value is not None and o.missing_reason:raise ValueError("missing reason on present value")
    if p.expected_unit!=o.unit:raise ValueError("declared outcome unit mismatch")
    if o.artifact:lab.artifact(project,o.artifact)
    if o.activity:lab.record(project,"run",o.activity)
    body={**o.model_dump(mode="json"),"exploratory":not p.frozen}
    with lab.transaction():
        lab._put(project,"observation",o.id,body)
        id=uid();lab._put(project,"observation_receipt",id,{"id":id,"observation":o.id,"at":now()})
    return body

def deviation(lab,project,protocol_id,note,author):
    protocol(lab,project,protocol_id)
    if not note or not author:raise ValueError("note and author required")
    id=uid();body={"id":id,"protocol":protocol_id,"note":note,"author":author,"at":now()}
    lab.put_record(project,"deviation",id,body);return body

def _import_run(lab,project,data,art):
    raw=loads(data)
    if not isinstance(raw,dict) or raw.get("schema")!="research-run/v1":raise ValueError("unsupported run schema")
    body={k:v for k,v in raw.items() if k!="schema"}
    body["evidence"]="imported_unverified"
    r=ActivityRun.model_validate(body)
    id=digest(canonical([r.origin,r.id]))
    raw_hash=digest(data if isinstance(data,bytes) else data.encode("utf-8"))
    record={"run":r.model_dump(mode="json"),"manifest_digest":raw_hash}
    existing=lab.db.execute("SELECT body FROM records WHERE project=? AND kind='external_run' AND id=?",(project,id)).fetchone()
    if existing and existing[0]!=canonical(record):raise Conflict("external run identity conflict")
    missing=[]
    for ref in r.inputs+r.outputs:
        try:
            a=lab.artifact(project,ref)
            if lab.verify_artifact(a.ref).integrity!="verified":missing.append(ref)
        except KeyError:missing.append(ref)
    with lab.transaction():
        lab._put(project,"external_run",id,record)
        receipt=uid();lab._put(project,"external_run_receipt",receipt,{"id":receipt,"run":id,"manifest":art.id,"missing":missing,"at":now()})
    return {"id":id,"declared_status":r.status,"local_execution":False,"missing":missing,"integrity":"incomplete" if missing else "verified_integrity"}

def import_run(lab,project,data):
    if isinstance(data,str):data=data.encode("utf-8")
    if not isinstance(data,bytes):raise ValueError("manifest bytes required")
    # Keep the exact supplied bytes even when parsing/identity validation fails.
    # This is an inert source record, never a native activity.
    art=lab.import_stream(project,io.BytesIO(data),"external-run.json","research-run-source/v1","json")
    try:
        return _import_run(lab,project,data,art)
    except (ValueError,TypeError,KeyError) as exc:
        rid=uid()
        lab.put_record(project,"external_import_failure",rid,{"id":rid,"manifest":art.id,"status":"invalid","reason":str(exc),"evidence":"imported_unverified","at":now()})
        raise

def _evidence(lab,project,id):
    try:
        art=lab.artifact(project,id)
        return {"kind":"artifact","integrity":lab.verify_artifact(art.ref).integrity,"ref":id}
    except KeyError:pass
    for kind in ("observation","run","external_run","deviation","claim"):
        try:
            r=lab.record(project,kind,id)
            refs=[r["artifact"]] if kind=="observation" and r.get("artifact") else r.get("inputs",[])+r.get("outputs",[])
            if kind=="external_run":refs=r["run"]["inputs"]+r["run"]["outputs"]
            if kind=="observation" and r.get("activity"):
                try:
                    run=lab.record(project,"run",r["activity"])
                    refs.extend(run["inputs"]+run["outputs"])
                except KeyError:return {"kind":kind,"integrity":"missing","ref":id,"imported":False}
            integrity="verified"
            for ref in refs:
                try:
                    if lab.verify_artifact(lab.artifact(project,ref).ref).integrity!="verified":integrity="corrupt"
                except KeyError:integrity="missing"
            if kind=="claim":
                # Claim targets are evidence records, never other claims; prevent recursive review cycles.
                links=r.get("links",[])
                targets={x.get("target") for x in links}
                claim_ids={x["id"] for x in lab.records(project,"claim")}
                if targets&claim_ids:integrity="corrupt"
                else:
                    for target in targets:
                        finding=_evidence(lab,project,target)
                        if finding["integrity"]!="verified":integrity=finding["integrity"];break
            return {"kind":kind,"integrity":integrity,"ref":id,"imported":kind=="external_run" or r.get("evidence")=="imported_unverified" or r.get("imported_unverified") is True}
        except KeyError:continue
    return {"kind":"unknown","integrity":"missing","ref":id}

def add_claim(lab,project,data):
    c=Claim.model_validate(data)
    if c.status!="draft":raise ValueError("new claim must be draft")
    protocol(lab,project,c.protocol)
    if c.parent:lab.record(project,"claim",c.parent)
    for e in c.links:
        if _evidence(lab,project,e.target)["kind"] in ("unknown","claim"):raise ValueError("unknown or non-admitted evidence target")
    lab.put_record(project,"claim",c.id,c.model_dump(mode="json"))
    return c

def claim_findings(lab,project,id):
    c=Claim.model_validate(lab.record(project,"claim",id))
    findings=[]
    for link in c.links:
        f=_evidence(lab,project,link.target);f["relation"]=link.relation
        if c.freshness=="follow_head" and f["kind"]=="artifact":
            f["superseded"]=any(x["from"]==link.target for x in lab.records(project,"metadata_revision"))
        findings.append(f)
    return findings

def review_claim(lab,project,id,reviewer,note,expected_revision):
    if expected_revision!=id:raise Conflict("review target changed")
    if any(x.get("parent")==id for x in lab.records(project,"claim")):raise Conflict("claim superseded")
    if not reviewer or not note:raise ValueError("reviewer and note required")
    if claim_status(lab,project,id)=="withdrawn":raise Conflict("claim withdrawn")
    findings=claim_findings(lab,project,id)
    if any(f["integrity"]!="verified" or f.get("superseded") for f in findings):raise ValueError("evidence incomplete or stale")
    rid=uid();body={"id":rid,"claim":id,"reviewer":reviewer,"note":note,"status":"reviewed","at":now(),"external_peer_review":False}
    lab.put_record(project,"review",rid,body);return body

def transition_claim(lab,project,id,status,actor,note):
    c=Claim.model_validate(lab.record(project,"claim",id))
    if status not in ("under_review","withdrawn") or not actor or not note:raise ValueError("invalid claim transition")
    if any(x.get("parent")==id for x in lab.records(project,"claim")):raise Conflict("claim superseded")
    rec={"id":uid(),"claim":id,"status":status,"actor":actor,"note":note,"at":now()}
    lab.put_record(project,"claim_transition",rec["id"],rec)
    return rec

def claim_status(lab,project,id):
    c=Claim.model_validate(lab.record(project,"claim",id))
    if any(x.get("parent")==id for x in lab.records(project,"claim")):return "superseded"
    events=[x for x in lab.records(project,"claim_transition") if x["claim"]==id]+[x for x in lab.records(project,"review") if x["claim"]==id]
    return max(events,key=lambda x:(x["at"],x["id"]))["status"] if events else c.status

def review_queue(lab,project):
    """Review state is separate from scientific validity and historical source assertion."""
    groups={"ready":[],"missing_or_corrupt":[],"superseded":[],"unverified":[],"withdrawn":[]}
    for c in lab.records(project,"claim"):
        id=c["id"];status=claim_status(lab,project,id);findings=claim_findings(lab,project,id)
        reviews=[r for r in lab.records(project,"review") if r["claim"]==id]
        imported=any(f.get("imported") for f in findings) or any(r.get("imported_unverified") for r in reviews)
        item={"id":id,"statement":c["statement"],"status":status,"findings":findings,"imported_assertions":imported,"scientific_validity":"not_assessed","reviews":reviews}
        if status=="withdrawn":group="withdrawn"
        elif status=="superseded" or any(f.get("superseded") for f in findings):group="superseded"
        elif any(f["integrity"]!="verified" for f in findings):group="missing_or_corrupt"
        elif imported:group="unverified"
        else:group="ready"
        groups[group].append(item)
    return groups
