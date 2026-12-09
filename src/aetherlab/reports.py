"""Pinned static research reports and bounded actual plots."""
import html
import io
import base64
from .canonical import canonical, digest
from .contracts import ScientificMetadata
from .workspace import uid, now
from .research import _evidence, claim_findings

def plot_series(lab,project,x,y,x_unit=None,y_unit=None,title="Reference series"):
    from .activities import _vector
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    if len(x)>100000 or len(x)!=len(y):raise ValueError("plot shape")
    xx=_vector(x)
    import numpy as np
    if any(v is not None and (type(v) not in (int,float) or not np.isfinite(v)) for v in y):raise ValueError("plot value")
    yy=np.array([np.nan if v is None else v for v in y],dtype=float)
    fig=Figure(figsize=(7,4),dpi=110);FigureCanvasAgg(fig)
    ax=fig.subplots();ax.plot(xx,yy,marker="." if len(x)<100 else None)
    ax.set_title(title);ax.set_xlabel("x ["+(x_unit or "unknown")+"]");ax.set_ylabel("y ["+(y_unit or "unknown")+"]");ax.grid(alpha=.25)
    fig.tight_layout();buf=io.BytesIO();fig.savefig(buf,format="png",metadata={"Software":"AetherLab"})
    art=lab.import_stream(project,io.BytesIO(buf.getvalue()),"plot.png","raster/v1","png",ScientificMetadata(title=title,extension={"x_unit":x_unit,"y_unit":y_unit,"plot_data_digest":digest(canonical({"x":x,"y":y}))}))
    return art

def build(lab,project,title,sections):
    if not isinstance(title,str) or not title or len(title)>4096 or not isinstance(sections,list) or not 1<=len(sections)<=50:raise ValueError("report limits")
    refs=[];html_parts=[];md_parts=[]
    for sec in sections:
        if set(sec)-{"kind","title","text","ref"}:raise ValueError("unknown report field")
        kind=sec["kind"];heading=sec.get("title",kind);note=sec.get("text","")
        if kind not in {"question","methods","evidence","figure","table","claim","limitations","bibliography"} or not isinstance(heading,str) or not isinstance(note,str):
            raise ValueError("invalid report section")
        details=""
        ref=sec.get("ref")
        image=""
        if ref:
            refs.append(ref)
            e=_evidence(lab,project,ref)
            if e["integrity"]!="verified":raise ValueError("report source missing or corrupt")
            details="Pinned "+ref+"; byte integrity verified; not a scientific validity judgment."
            if e["kind"]=="external_run":details+=" Imported assertion; not observed local execution."
            if kind=="claim":
                claim=lab.record(project,"claim",ref)
                details+=" "+claim["statement"]+"; findings: "+canonical(claim_findings(lab,project,ref)).decode()
            if e["kind"]=="run":
                details+=" "+canonical(lab.record(project,"run",ref)).decode()
            if e["kind"]=="artifact":
                a=lab.artifact(project,ref);details+=" Unit: "+str(a.metadata.unit)+"; format: "+a.ref.format
                if kind=="figure":
                    from .previews import preview
                    prev=preview(lab,project,ref)
                    if prev.get("kind")!="raster":raise ValueError("admitted raster required")
                    image='<img alt="Pinned scientific figure" src="data:image/png;base64,'+prev["png_base64"]+'">'
                if kind=="table":
                    from .previews import preview
                    details+=" "+canonical(preview(lab,project,ref,20)).decode()
        html_parts.append("<section><h2>"+html.escape(heading)+"</h2><p>"+html.escape(note)+"</p><pre>"+html.escape(details)+"</pre>"+image+"</section>")
        # Raw HTML in Markdown is escaped; plain rendered report has no script.
        md_parts.append("## "+html.escape(heading)+"\n\n"+html.escape(note)+"\n\n"+html.escape(details))
    doc="""<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'"><title>"""+html.escape(title)+"""</title><style>body{font:16px system-ui;max-width:900px;margin:3rem auto;padding:1rem;color:#17233b}section{border-top:1px solid #ddd}pre{white-space:pre-wrap;overflow-wrap:anywhere}img{max-width:100%}</style><h1>"""+html.escape(title)+"</h1><p>Local research record. Integrity is not scientific validity or independent replication.</p>"+''.join(html_parts)+"</html>"
    md="# "+html.escape(title)+"\n\n"+"\n\n".join(md_parts)+"\n"
    with lab.transaction():
        a=lab.import_stream(project,io.BytesIO(doc.encode()),"report.html","report-html/v1","opaque",ScientificMetadata(title=title))
        b=lab.import_stream(project,io.BytesIO(md.encode()),"report.md","report-markdown/v1","markdown",ScientificMetadata(title=title))
        id=uid();rec={"id":id,"title":title,"sections":sections,"refs":refs,"html":a.id,"markdown":b.id,"created_at":now()}
        lab.put_record(project,"report",id,rec)
    return rec
