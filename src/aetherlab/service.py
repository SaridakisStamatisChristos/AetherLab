"""Shared explicit operation surface for local interfaces."""
from .canonical import canonical, loads
from .contracts import ScientificMetadata, ComparisonPolicy
from .workspace import uid, now

class Service:
    def __init__(self,lab): self.lab=lab
    def dispatch(self,operation,args):
        if not isinstance(args,dict):raise ValueError("object arguments required")
        # No reflective dispatch, arbitrary import, shell or project-supplied path.
        lab=self.lab
        from . import catalog as cat, previews, research, activities, comparison, capabilities, reports
        from . import bundles, recovery
        def dumped(r):
            if hasattr(r,"model_dump"):
                result=r.model_dump(mode="json")
                if hasattr(r,"id"):result["id"]=r.id
                return result
            return r
        def models(xs):return [dumped(x) for x in xs]
        a=dict(args)
        if operation=="gallery_list":
            from .gallery import definitions
            return definitions()
        if operation=="gallery_load":
            from .gallery import load
            return load(lab,a["id"])
        if operation=="projects":return models(lab.list_projects())
        if operation=="project_new":return dumped(lab.create_project(**a))
        if operation=="project_edit":return dumped(lab.edit_project(**a))
        project=a.pop("project",None)
        if not isinstance(project,str):raise ValueError("project id required")
        lab.project(project)
        if operation=="project":return dumped(lab.project(project))
        if operation=="project_checkpoint":return dumped(lab.checkpoint_project(project,a["expected_revision"]))
        if operation=="project_revisions":return [loads(r[0]) for r in lab.db.execute("SELECT body FROM revisions WHERE project=? ORDER BY rowid",(project,))]
        if operation=="manifest":
            from .exchange import manifest
            return manifest(lab,project,**a)
        if operation=="artifacts":return models(lab.list_artifacts(project))
        if operation=="artifact":return dumped(lab.artifact(project,a["id"]))
        if operation=="receipts":return [loads(r[0]) for r in lab.db.execute("SELECT body FROM receipts WHERE project=? AND artifact=? ORDER BY id",(project,a["id"]))]
        if operation=="preview":return previews.preview(lab,project,**a)
        if operation=="verify":return dumped(lab.verify_artifact(lab.artifact(project,a["id"]).ref))
        if operation=="metadata":return dumped(cat.revise_metadata(lab,project,**a))
        if operation=="search":return cat.search(lab,project,**a)
        if operation=="search_rebuild":return cat.rebuild_index(lab,project)
        if operation=="collection":return cat.collection(lab,project,**a)
        if operation=="collection_resolve":return cat.resolve_collection(lab,project,a["id"])
        if operation=="normalize_csv":
            from .exports import normalize_csv
            return dumped(normalize_csv(lab,project,**a))
        if operation=="node":return cat.node(lab,project,**a)
        if operation=="edge":
            if a["edge"].get("evidence")!="user_declared":raise ValueError("only user-declared edges are admitted through this interface")
            return dumped(cat.add_edge(lab,project,a["edge"]))
        if operation=="lineage":return cat.lineage(lab,project,**a)
        if operation=="graph":
            return {"nodes":lab.records(project,"node"),"edges":[loads(r[0]) for r in lab.db.execute("SELECT body FROM edges WHERE project=? ORDER BY source,target,relation",(project,))]}
        if operation=="protocol_save":return dumped(lab.save_protocol(project,**a))
        if operation=="protocols":
            return [loads(r[0]) for r in lab.db.execute("SELECT body FROM protocols WHERE project=? ORDER BY rowid",(project,))]
        if operation=="observe":return research.observe(lab,project,a["observation"])
        if operation=="deviation":return research.deviation(lab,project,**a)
        if operation=="external_run":return research.import_run(lab,project,a["manifest"].encode("utf-8"))
        if operation=="claim":return dumped(research.add_claim(lab,project,a["claim"]))
        if operation=="claim_findings":return research.claim_findings(lab,project,a["id"])
        if operation=="claim_transition":return research.transition_claim(lab,project,**a)
        if operation=="claim_status":return research.claim_status(lab,project,a["id"])
        if operation=="review_queue":return research.review_queue(lab,project)
        if operation=="review":return research.review_claim(lab,project,**a)
        if operation=="activity_list":return activities.REGISTRY
        if operation=="activity_run":return dumped(activities.run(lab,project,**a))
        if operation=="activity_rerun":return dumped(activities.rerun(lab,project,**a))
        if operation=="compare":
            p=ComparisonPolicy.model_validate(a.pop("policy",{}))
            r=comparison.compare_artifacts(lab,project,policy=p,**a)
            id=uid();body={"id":id,"candidate":a["candidate"],"reference":a["reference"],"result":dumped(r),"at":now()}
            lab.put_record(project,"comparison",id,body);return body
        if operation=="capability_register":return capabilities.register(lab,project,a["descriptor"].encode("utf-8"))
        if operation=="capabilities":return capabilities.catalog(lab,project,**a)
        if operation=="plot":return dumped(reports.plot_series(lab,project,**a))
        if operation=="report":return reports.build(lab,project,**a)
        if operation=="revision_diff":return recovery.revision_diff(lab,project,**a)
        if operation=="records":
            if a["kind"] not in bundles.KINDS:raise ValueError("unknown record type")
            return lab.records(project,a["kind"])
        raise ValueError("unknown operation")
