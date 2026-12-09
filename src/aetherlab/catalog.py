"""Metadata revisions, deterministic catalog search, typed provenance."""
from collections import deque
import re
from .canonical import canonical, digest, loads
from .contracts import ArtifactVersion, ArtifactRef, ScientificMetadata, ProvenanceEdge, Identifier
from .workspace import uid, now, Conflict
from pydantic import TypeAdapter

def revise_metadata(lab,project,old_id,metadata):
    old=lab.artifact(project,old_id)
    if lab.verify_artifact(old.ref).integrity!="verified": raise ValueError("artifact integrity")
    meta=ScientificMetadata.model_validate(metadata)
    ref=ArtifactRef(format=old.ref.format,declared_schema=old.ref.declared_schema,raw_digest=old.ref.raw_digest,metadata_digest=digest(meta.bytes()))
    new=ArtifactVersion(ref=ref,metadata=meta,size=old.size)
    with lab.transaction():
        if new.id!=old_id:
            if not lab.db.execute("SELECT 1 FROM artifacts WHERE project=? AND id=?",(project,new.id)).fetchone():
                if len(lab.list_artifacts(project))>=lab.limits.records: raise ValueError("catalog limit")
                lab.db.execute("INSERT INTO artifacts VALUES (?,?,?,?,?)",(project,new.id,ref.raw_digest,new.size,new.bytes()))
            lab._put(project,"metadata_revision",uid(),{"from":old_id,"to":new.id,"created_at":now()})
    return new

def collection(lab,project,title,ids,mode="pinned"):
    if mode not in ("pinned","follow_head"):raise ValueError("collection mode")
    if not title or len(title)>4096 or len(ids)>10000: raise ValueError("collection bounds")
    if len(set(ids))!=len(ids): raise ValueError("duplicate members")
    for id in ids: lab.artifact(project,id)
    record={"id":uid(),"title":title,"members":ids,"mode":mode}
    lab.put_record(project,"collection",record["id"],record)
    return record

def _tokens(s): return set(re.findall(r"\w+",s.casefold(),flags=re.UNICODE))

def search(lab,project,query="",tag=None,kind=None,license=None,after="",limit=50,snapshot=None,status=None,imported_from=None,imported_to=None):
    if status not in (None,"present_unchecked","missing"):raise ValueError("unsupported catalog status")
    for value in (imported_from,imported_to):
        if value is not None:
            from datetime import date
            if not isinstance(value,str) or date.fromisoformat(value).isoformat()!=value:raise ValueError("date must be YYYY-MM-DD")
    if imported_from and imported_to and imported_from>imported_to:raise ValueError("invalid date range")
    if len(query)>4096 or not 1<=limit<=200: raise ValueError("query bounds")
    lab.project(project)
    q=_tokens(query); results=[]
    exact=bool(re.fullmatch("[0-9a-f]{64}",query))
    maximum=lab.db.execute("SELECT coalesce(max(rowid),0) FROM artifacts WHERE project=?",(project,)).fetchone()[0]
    if snapshot is None:snapshot=maximum
    if type(snapshot) is not int or not 0<=snapshot<=maximum:raise ValueError("invalid catalog snapshot")
    dates={}
    if imported_from or imported_to:
        for row in lab.db.execute("SELECT artifact,body FROM receipts WHERE project=?",(project,)):
            d=loads(row[1])["imported_at"][:10]
            if (not imported_from or d>=imported_from) and (not imported_to or d<=imported_to):dates[row[0]]=True
    for row in lab.db.execute("SELECT id,body FROM artifacts WHERE project=? AND id>? AND rowid<=? ORDER BY id",(project,after,snapshot)):
        art=ArtifactVersion.model_validate(loads(row[1])); m=art.metadata
        if tag is not None and tag not in m.tags: continue
        if kind is not None and kind!=art.ref.format: continue
        if license is not None and license!=m.license: continue
        if (imported_from or imported_to) and art.id not in dates:continue
        if status is not None:
            path=lab.blobs/art.ref.raw_digest
            present=path.is_file() and not path.is_symlink()
            if present!=(status=="present_unchecked"):continue
        # Only explicitly supplied bounded preview text is searchable, never raw datasets.
        excerpt=m.extension.get("search_preview","")
        if not isinstance(excerpt,str):excerpt=""
        text=" ".join([m.title,m.description,*m.tags,excerpt[:8192]])
        if exact:
            if query not in (art.id,art.ref.raw_digest):continue
        elif not q.issubset(_tokens(text)):continue
        results.append({"id":art.id,**art.model_dump(mode="json")})
        if len(results)>limit: break
    return {"items":results[:limit],"next":results[limit-1]["id"] if len(results)>limit else None,"index":"authority_scan","snapshot":snapshot,"freshness":"authoritative"}

def node(lab,project,id,kind,label,external=False):
    TypeAdapter(Identifier).validate_python(id)
    if kind not in ("entity","activity","agent","external"): raise ValueError("node kind")
    if kind=="external" and not external: raise ValueError("external placeholder requires explicit flag")
    if kind=="entity": lab.artifact(project,id)
    record={"id":id,"kind":kind,"label":label,"external":external}
    lab.put_record(project,"node",id,record)
    return record

def _adj(lab,project,reverse=False):
    result={}
    for s,t in lab.db.execute("SELECT source,target FROM edges WHERE project=? AND relation='derives'",(project,)):
        if reverse:s,t=t,s
        result.setdefault(s,set()).add(t)
    return result

def reachable(adj,start):
    seen=set(); queue=deque(adj.get(start,()))
    while queue:
        v=queue.popleft()
        if v in seen: continue
        seen.add(v); queue.extend(adj.get(v,()))
    return seen

def lineage(lab,project,id,reverse=False):
    lab.record(project,"node",id)
    return sorted(reachable(_adj(lab,project,reverse),id))

def add_edge(lab,project,edge):
    e=ProvenanceEdge.model_validate(edge)
    with lab.transaction():
        s=lab.record(project,"node",e.source); t=lab.record(project,"node",e.target)
        if e.relation=="derives":
            if s["kind"] not in ("entity","activity","external") or t["kind"] not in ("entity","activity","external"):
                raise ValueError("invalid derivation node")
            if s["kind"]==t["kind"] and s["kind"]!="external": raise ValueError("derivation requires entity/activity alternation")
            if e.source==e.target or e.source in reachable(_adj(lab,project),e.target):
                raise ValueError("derivation cycle")
        existing=lab.db.execute("SELECT body FROM edges WHERE project=? AND source=? AND target=? AND relation=?",(project,e.source,e.target,e.relation)).fetchone()
        if existing:
            if existing[0]!=e.bytes(): raise Conflict("edge conflict")
            return e
        if lab.db.execute("SELECT count(*) FROM edges WHERE project=?",(project,)).fetchone()[0]>=lab.limits.edges: raise ValueError("edge limit")
        lab.db.execute("INSERT INTO edges VALUES (?,?,?,?,?)",(project,e.source,e.target,e.relation,e.bytes()))
        lab._audit("edge",e.source)
    return e

def resolve_collection(lab,project,id):
    record=lab.record(project,"collection",id)
    if record["mode"]=="pinned":return record
    links={}
    for r in lab.records(project,"metadata_revision"):links.setdefault(r["from"],set()).add(r["to"])
    members=[]
    for ref in record["members"]:
        seen=set()
        while ref in links:
            if ref in seen or len(links[ref])!=1:raise Conflict("ambiguous metadata head")
            seen.add(ref);ref=next(iter(links[ref]))
        members.append(ref)
    return {**record,"resolved":members}
