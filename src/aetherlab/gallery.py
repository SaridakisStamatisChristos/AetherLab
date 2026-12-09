"""Editable synthetic gallery: setup is inert; execution is a separate approved action."""
import io
import tempfile
from pathlib import Path
from importlib.resources import files
from .canonical import loads,canonical
from .contracts import ScientificMetadata,ComparisonPolicy
from .workspace import uid
from . import catalog, research, previews, capabilities, reports, bundles, recovery, activities, comparison

def definitions():
    return loads(files("aetherlab").joinpath("static","gallery.json").read_bytes())

def load(lab,id):
    e=next((x for x in definitions() if x["id"]==id),None)
    if e is None:raise ValueError("unknown example")
    p=lab.create_project(e["title"])
    pr=lab.save_protocol(p.id,p.revision,**e["protocol"],frozen=True)
    artifact=lab.import_stream(p.id,io.BytesIO(canonical({"fixture":True,"example":e})),"example.json","synthetic-example/v1","json",ScientificMetadata(title=e["id"]+" synthetic instructions",license="MIT"))
    return {**e,"project":p.model_dump(mode="json"),"protocol_template":e["protocol"],"protocol":pr.id,"fixture":artifact.id,"executed":False}

def exercise(lab,id,approved=False):
    if approved is not True:raise ValueError("explicit example execution approval required")
    e=load(lab,id);p=e["project"]["id"];pr=e["protocol"]
    result={}
    def artifact(data,name="fixture.dat",format="opaque",**meta):
        return lab.import_stream(p,io.BytesIO(data),name,format+"/v1",format,ScientificMetadata(title="Synthetic fixture",license="MIT",**meta))
    def arr(a,unit="m"):
        import numpy as np
        b=io.BytesIO();np.save(b,np.asarray(a,dtype=float));return artifact(b.getvalue(),"array.npy","npy",unit=unit)
    if e["operation"]:
        r=activities.run(lab,p,e["operation"],e["parameters"],approved=True)
        result={"run":r.id,"status":r.status}
        if r.outputs:result["output"]=loads(lab.read_artifact(p,r.outputs[0]))
        if id=="EX04":
            column=activities.run(lab,p,"column_summary",{"rows":[{"v":1},{"v":None},{"v":3}],"column":"v","missing_policy":"omit"},approved=True)
            result["column_run"]=column.id
        if id=="EX05":
            bad=activities.run(lab,p,"least_squares",{"x":[[0,0],[1,2],[2,4]],"y":[1,3,5]},approved=True)
            result["rank_failure"]=bad.status
        if id=="EX07":
            r2=activities.rerun(lab,p,r.id,True)
            result["repeat_same_output"]=r.outputs==r2.outputs and r.id!=r2.id
    elif id=="EX02":
        a=artifact(b"abc","one.dat",unit="m");b=artifact(b"abc","two.dat",unit="m");c=artifact(b"abc","three.dat",unit="cm")
        result={"same_semantic":a.id==b.id,"different_unit":a.id!=c.id,"raw_digest":a.ref.raw_digest}
    elif id=="EX03":
        spec={"columns":[{"name":"id","kind":"int64"},{"name":"value","kind":"decimal","null_token":"NA"},{"name":"note","kind":"string"}]}
        a=artifact('\ufeffid,value,note\n9007199254740993,1.25,"a,b"\n9007199254740994,NA,""\n9007199254740995,-2.50,NULL\n'.encode(),"measure.csv","csv",extension={"table_spec":spec})
        result=previews.preview(lab,p,a.id)
    elif id=="EX08":
        a,b,c=arr([1.0001,9.999]),arr([1,10]),arr([1,10],"cm")
        result={"tolerance":comparison.compare_artifacts(lab,p,a.id,b.id,ComparisonPolicy(atol=.0002,rtol=.0001)).outcome,
                "tight":comparison.compare_artifacts(lab,p,a.id,b.id,ComparisonPolicy(atol=0.,rtol=.00001)).outcome,
                "unit":comparison.compare_artifacts(lab,p,b.id,c.id).outcome}
        residual=activities.run(lab,p,"residuals",{"candidate":[1.0001,9.999],"reference":[1.,10.]},approved=True)
        if residual.status!="completed":raise ValueError("residual fixture failed: "+str(residual.warnings))
    elif id=="EX09":
        research.observe(lab,p,{"id":"obs","protocol":pr,"logical_unit":"synthetic1","value":1})
        r=lab.save_protocol(p,pr,"Amended synthetic question",atol=.01,frozen=True)
        research.deviation(lab,p,pr,"Synthetic amendment example","fixture author")
        result={"original":pr,"amended":r.id,"observation_protocol":lab.record(p,"observation","obs")["protocol"]}
    elif id=="EX10":
        for ident in ("support","contrary"):research.observe(lab,p,{"id":ident,"protocol":pr,"logical_unit":ident,"value":1})
        c=research.add_claim(lab,p,{"id":"synthetic-claim","statement":"Fixture interpretation","protocol":pr,"links":[{"target":"support","relation":"supports"},{"target":"contrary","relation":"contradicts"}]})
        result=research.review_claim(lab,p,c.id,"fixture reviewer","Demonstration only",c.id)
    elif id=="EX11":
        a,b,c,d=[artifact(x.encode(),x+".dat") for x in ("raw","left","right","final")]
        for n in (a,b,c,d):catalog.node(lab,p,n.id,"entity",n.id[:8])
        for n in ("left-act","right-act","join-act"):catalog.node(lab,p,n,"activity",n)
        for s,t in ((a.id,"left-act"),("left-act",b.id),(a.id,"right-act"),("right-act",c.id),(b.id,"join-act"),(c.id,"join-act"),("join-act",d.id)):
            catalog.add_edge(lab,p,{"source":s,"target":t,"relation":"derives","evidence":"user_declared"})
        result={"ancestors":catalog.lineage(lab,p,d.id,True)}
    elif id=="EX13":
        a=artifact(b"synthetic external output")
        manifest=canonical({"schema":"research-run/v1","id":"external-1","origin":"synthetic","activity":"declared","activity_version":"1","status":"completed","started_at":"2026-01-01","outputs":[a.id]})
        research.import_run(lab,p,manifest);result=research.import_run(lab,p,manifest)
        result["logical_runs"]=len(lab.records(p,"external_run"));result["receipts"]=len(lab.records(p,"external_run_receipt"))
    elif id=="EX14":
        a=artifact(canonical({"cells":[{"cell_type":"code","source":"open('never-created','w').write('fixture')"}]}),"fixture.ipynb","ipynb")
        result=previews.preview(lab,p,a.id)
    elif id=="EX15":
        d={"namespace":"synthetic","id":"declared","version":"1","input_schemas":["array/v1"],"output_schemas":["scalar/v1"]}
        capabilities.register(lab,p,canonical(d));capabilities.register(lab,p,canonical({**d,"documentation":"inert:conflict"}))
        result={"entries":capabilities.catalog(lab,p)}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);fixture=root/"standalone.json";fixture.write_bytes(canonical({**d,"id":"available"}))
            first=capabilities.discover(lab,p,root)
            fixture.unlink();second=capabilities.discover(lab,p,root)
            result["availability"]=[r["state"] for r in capabilities.catalog(lab,p,second["discovery"]) if r["descriptor"]["id"]=="available"]
    elif id=="EX16":
        a=artifact(b"one",tags=["calibration"]);b=artifact(b"two",tags=["calibration"])
        result={"collection":catalog.collection(lab,p,"Pinned",[a.id,b.id]),"search":catalog.search(lab,p,tag="calibration")}
    elif id=="EX17":
        plot=reports.plot_series(lab,p,[0,1,2,3,4],[1,3,5,7,9],"s","m","Synthetic calibration")
        a=artifact(b"x,y\n0,1\n1,3\n2,5\n","calibration.csv","csv",extension={"table_spec":{"columns":[{"name":"x","kind":"int64"},{"name":"y","kind":"int64"}]}})
        research.observe(lab,p,{"id":"calibration_obs","protocol":pr,"logical_unit":"synthetic_series","value":2,"artifact":a.id})
        c=research.add_claim(lab,p,{"id":"calibration_claim","protocol":pr,"statement":"Synthetic series has slope 2 by construction","links":[{"target":"calibration_obs","relation":"supports"}]})
        result=reports.build(lab,p,"Calibration report",[{"kind":"figure","ref":plot.id},{"kind":"table","ref":a.id},{"kind":"claim","ref":c.id},{"kind":"limitations","text":e["limitations"]}])
    elif id=="EX18":
        a=artifact(b"abc")
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);path=root/"project.zip";bundles.export(lab,p,path)
            verify=bundles.verify(path);q=bundles.import_bundle(lab,path)
            result={"verification":verify["status"],"exact_bytes":lab.read_artifact(q.id,a.id)==b"abc"}
            # Full backup of current workspace can exceed the example's scope; use an isolated copy.
            with type(lab).open(root/"isolated") as isolated:
                imported=bundles.import_bundle(isolated,path)
                recovery.backup(isolated,root/"backup.zip")
            recovery.restore(root/"backup.zip",root/"restored")
            with type(lab).open(root/"restored") as restored:
                result["restored"]=restored.read_artifact(imported.id,a.id)==b"abc"
    return {"example":id,"project":p,"result":result}
