"""Metadata revisions, deterministic catalog search, typed provenance."""
from collections import deque
import re
import sqlite3
import functools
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

def _metadata_tokens(m):
    excerpt=m.extension.get("search_preview","")
    if not isinstance(excerpt,str):excerpt=""
    return _tokens(" ".join([m.title,m.description,*m.tags,excerpt[:8192]]))

def _fts_token(token):
    return "t"+digest(token.encode("utf-8"))

def _index_signature(lab,project):
    row=lab.db.execute("SELECT count(*),coalesce(max(rowid),0) FROM artifacts WHERE project=?",(project,)).fetchone()
    return (project,row[0],row[1])

def rebuild_index(lab,project):
    """Ephemeral derived index, one bounded project, authority remains SQLite catalog."""
    with lab._mutex:
        lab.project(project);signature=_index_signature(lab,project)
        lab._search_index=None
        try:
            with lab.transaction():
                lab.db.execute("DROP TABLE IF EXISTS temp.aetherlab_search_index")
                lab.db.execute("CREATE VIRTUAL TABLE temp.aetherlab_search_index USING fts5(artifact UNINDEXED,tokens)")
                total=0
                for id,body in lab.db.execute("SELECT id,body FROM artifacts WHERE project=? ORDER BY id",(project,)):
                    tokens=_metadata_tokens(ArtifactVersion.model_validate(loads(body)).metadata)
                    total+=len(tokens)
                    if len(tokens)>4096 or total>1_000_000:raise ValueError("FTS derived index budget; authority fallback")
                    lab.db.execute("INSERT INTO temp.aetherlab_search_index VALUES (?,?)",(id," ".join(_fts_token(t) for t in sorted(tokens))))
            lab._search_index=signature
            return {"index":"fts5","records":signature[1],"catalog_rowid":signature[2],"freshness":"rebuilt"}
        except (sqlite3.Error,ValueError) as exc:
            return {"index":"authority_scan","records":signature[1],"catalog_rowid":signature[2],"freshness":"authoritative","reason":str(exc)}

def _serialized_search(method):
    @functools.wraps(method)
    def call(lab,*args,**kwargs):
        with lab._mutex:return method(lab,*args,**kwargs)
    return call

@_serialized_search
def search(lab,project,query="",tag=None,kind=None,license=None,after="",limit=50,snapshot=None,status=None,imported_from=None,imported_to=None,index_mode="auto"):
    if index_mode not in ("auto","fallback","fts5"):raise ValueError("invalid index mode")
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
    candidates=None;index="authority_scan";freshness="authoritative"
    if q and not exact and index_mode!="fallback":
        if getattr(lab,"_search_index",None)!=_index_signature(lab,project):
            info=rebuild_index(lab,project);freshness=info["freshness"]
        if getattr(lab,"_search_index",None)==_index_signature(lab,project):
            try:
                match=" AND ".join(_fts_token(t) for t in sorted(q))
                candidates={r[0] for r in lab.db.execute("SELECT artifact FROM temp.aetherlab_search_index WHERE tokens MATCH ?",(match,))}
                index="fts5"
            except sqlite3.Error:lab._search_index=None
        if index_mode=="fts5" and candidates is None:raise ValueError("FTS5 index unavailable or over budget")
    dates={}
    if imported_from or imported_to:
        for row in lab.db.execute("SELECT artifact,body FROM receipts WHERE project=?",(project,)):
            d=loads(row[1])["imported_at"][:10]
            if (not imported_from or d>=imported_from) and (not imported_to or d<=imported_to):dates[row[0]]=True
    for row in lab.db.execute("SELECT id,body FROM artifacts WHERE project=? AND id>? AND rowid<=? ORDER BY id",(project,after,snapshot)):
        if candidates is not None and row[0] not in candidates:continue
        art=ArtifactVersion.model_validate(loads(row[1])); m=art.metadata
        if tag is not None and tag not in m.tags: continue
        if kind is not None and kind!=art.ref.format: continue
        if license is not None and license!=m.license: continue
        if (imported_from or imported_to) and art.id not in dates:continue
        if status is not None:
            path=lab.blobs/art.ref.raw_digest
            present=path.is_file() and not path.is_symlink()
            if present!=(status=="present_unchecked"):continue
        if exact:
            if query not in (art.id,art.ref.raw_digest):continue
        elif not q.issubset(_metadata_tokens(m)):continue
        results.append({"id":art.id,**art.model_dump(mode="json")})
        if len(results)>limit: break
    return {"items":results[:limit],"next":results[limit-1]["id"] if len(results)>limit else None,"index":index,"snapshot":snapshot,"freshness":freshness}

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
