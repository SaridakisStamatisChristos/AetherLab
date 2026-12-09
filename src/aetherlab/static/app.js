"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="session"]').content;
let project="", revision="", protocolHead="", cursor=null, catalogSnapshot=null, active="artifacts", job=null, reportId=null, examples=[];
function status(s){$("status").textContent=s;}
function value(id){return $(id).value;}
function lines(id){return value(id).split(/\r?\n/).map(x=>x.trim()).filter(Boolean);}
function show(id,data){$(id).textContent=typeof data==="string"?data:JSON.stringify(data,null,2);}
function parse(id){return JSON.parse(value(id));}
async function request(path,options={}){
  const headers={"X-AetherLab-Token":token,...options.headers};
  const r=await fetch(path,{...options,headers});
  if(!r.ok){let detail;try{detail=await r.json();}catch{detail={error:r.statusText};}throw Error(detail.error||r.statusText);}
  return r;
}
async function api(operation,args={}){
  // JSON editor arguments are passed as text to the API where exact integers are needed.
  const body=JSON.stringify({operation,args});
  return (await request("/api/call",{method:"POST",headers:{"Content-Type":"application/json"},body})).json();
}
async function call(op,args={}){if(!project)throw Error("Select a project");return api(op,{project,...args});}
async function rawCall(op,rawArgs){
  if(!project)throw Error("Select a project");
  // Preserve user-entered large integers: raw JSON is parsed only by Python.
  const body='{"operation":'+JSON.stringify(op)+',"args":{"project":'+JSON.stringify(project)+','+rawArgs+'}}';
  return (await request("/api/call",{method:"POST",headers:{"Content-Type":"application/json"},body})).json();
}
function click(id,fn){$(id).addEventListener("click",()=>perform(fn));}
function form(id,fn){$(id).addEventListener("submit",e=>{e.preventDefault();perform(()=>fn(e));});}
async function perform(fn){try{status("Working…");await fn();status("Ready · operation completed");}catch(e){status(e.message);}}
function option(value,label){const o=document.createElement("option");o.value=value;o.textContent=label;return o;}
function table(target,headers,rows,action){
  target.replaceChildren();
  const t=document.createElement("table"),head=document.createElement("thead"),tr=document.createElement("tr");
  for(const h of headers){const th=document.createElement("th");th.textContent=h;tr.append(th);}
  if(action){const th=document.createElement("th");th.textContent="Select";tr.append(th);}
  head.append(tr);t.append(head);
  const body=document.createElement("tbody");
  for(const row of rows){const line=document.createElement("tr");for(const v of row.cells){
    const td=document.createElement("td");
    if(v===null){td.textContent="NULL";td.className="null";}else if(v!==undefined&&typeof v==="object"){td.textContent=v.int64??v.integer??v.decimal??v.exact_integer??JSON.stringify(v);}else{td.textContent=v??"";}
    line.append(td);
  }if(action){const td=document.createElement("td"),b=document.createElement("button");b.type="button";b.textContent="Select";b.addEventListener("click",()=>perform(()=>action(row.id)));td.append(b);line.append(td);}body.append(line);}
  t.append(body);target.append(t);
}
async function projects(select){
  const ps=await api("projects");$("projects").replaceChildren(option("","Select a project"));
  for(const p of ps)$("projects").append(option(p.id,p.title+(p.archived?" (archived)":"")));
  if(select)project=select;else if(!ps.some(p=>p.id===project))project=ps[0]?.id||"";
  $("projects").value=project;
  if(project){const p=await call("project");revision=p.revision;$("active-title").textContent=p.title;$("project-meta").textContent="Revision "+revision;$("rename-title").value=p.title;$("archive-project").checked=p.archived;await revisionOptions();await refresh();}
}
async function revisionOptions(){
  const rs=await call("project_revisions");
  for(const id of ["revision-before","revision-after"]){$(id).replaceChildren(...rs.map(r=>option(r.id,r.title+" · "+r.id.slice(0,8))));}
  $("revision-before").value=rs[0]?.id||"";$("revision-after").value=rs.at(-1)?.id||"";
}
async function catalog(after=""){
  const r=await call("search",{query:value("query"),tag:value("tag")||null,kind:value("kind")||null,license:value("license-filter")||null,status:value("status-filter")||null,imported_from:value("date-from")||null,imported_to:value("date-to")||null,after,limit:30,snapshot:after?catalogSnapshot:null});
  catalogSnapshot=r.snapshot;cursor=r.next;$("index-state").textContent=r.index+" · "+r.freshness;$("next-page").disabled=!cursor;
  table($("artifact-list"),["Title","Format","Unit","Exact version"],r.items.map(a=>({id:a.id,cells:[a.metadata.title||"(untitled)",a.ref.format,a.metadata.unit??"Unknown",a.id]})),async id=>{$("artifact-id").value=id;await inspect();});
}
async function inspect(){
  const id=value("artifact-id");const a=await call("artifact",{id});show("artifact-detail",a);$("metadata-json").value=JSON.stringify(a.metadata,null,2);
  try{show("receipts",await call("receipts",{id}));}catch(e){show("receipts",e.message);}
}
async function preview(){
  const r=await call("preview",{id:value("artifact-id"),table_spec:value("table-spec").trim()?parse("table-spec"):null,limit:100});
  const out=$("preview-output");out.replaceChildren();
  const p=document.createElement("p");p.textContent=r.kind+(r.truncated?" · truncated preview":"")+(r.row_count!==undefined?" · "+r.row_count+" rows":"");out.append(p);
  if(r.kind==="table"){const wrapper=document.createElement("div");wrapper.className="table-wrap";out.append(wrapper);table(wrapper,["Row",...r.columns],r.rows.map(row=>({cells:[row.row_id,...row.cells]})));}
  else if(r.kind==="raster"){const im=document.createElement("img");im.alt="Decoded bounded raster preview";im.src="data:image/png;base64,"+r.png_base64;out.append(im);}
  else {const pre=document.createElement("pre");pre.textContent=JSON.stringify(r,null,2);out.append(pre);}
}
async function protocols(){
  const items=await call("protocols");protocolHead=items.at(-1)?.id||revision;
  $("protocol-id").value=items.at(-1)?.id||"";
  table($("protocol-history"),["Question","Frozen","Exact revision"],items.map(x=>({id:x.id,cells:[x.question,x.frozen?"yes":"draft",x.id]})),async id=>{const p=items.find(x=>x.id===id);$("protocol-id").value=id;$("question").value=p.question;const {id:ignore,project_id,parent,created_at,schema_version,question,frozen,...fields}=p;$("protocol-json").value=JSON.stringify(fields,null,2);$("freeze").checked=frozen;});
  show("observations",{observations:await call("records",{kind:"observation"}),deviations:await call("records",{kind:"deviation"})});
}
async function graph(){
  const data=await call("graph");const out=$("graph");out.replaceChildren();
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  const nodes=data.nodes.slice(0,80),positions=new Map();const w=700,h=Math.max(160,Math.ceil(nodes.length/4)*75);
  svg.setAttribute("viewBox","0 0 "+w+" "+h);svg.setAttribute("role","img");svg.setAttribute("aria-label","Provenance graph; accessible table below");
  nodes.forEach((n,i)=>positions.set(n.id,[20+(i%4)*170,24+Math.floor(i/4)*75]));
  const defs=document.createElementNS(ns,"defs"),marker=document.createElementNS(ns,"marker"),arrow=document.createElementNS(ns,"path");marker.setAttribute("id","direction");marker.setAttribute("viewBox","0 0 10 10");marker.setAttribute("refX","8");marker.setAttribute("refY","5");marker.setAttribute("markerWidth","6");marker.setAttribute("markerHeight","6");marker.setAttribute("orient","auto-start-reverse");arrow.setAttribute("d","M 0 0 L 10 5 L 0 10 z");arrow.setAttribute("fill","#64889e");marker.append(arrow);defs.append(marker);svg.append(defs);
  for(const e of data.edges){if(!positions.has(e.source)||!positions.has(e.target))continue;const a=positions.get(e.source),b=positions.get(e.target),l=document.createElementNS(ns,"line");l.setAttribute("x1",a[0]+75);l.setAttribute("y1",a[1]+18);l.setAttribute("x2",b[0]+75);l.setAttribute("y2",b[1]+18);l.setAttribute("marker-end","url(#direction)");const tooltip=document.createElementNS(ns,"title");tooltip.textContent=e.relation+" · "+e.evidence;l.append(tooltip);if(e.relation!=="derives")l.setAttribute("stroke-dasharray","4 3");svg.append(l);}
  for(const n of nodes){const [x,y]=positions.get(n.id),g=document.createElementNS(ns,"g"),r=document.createElementNS(ns,"rect"),t=document.createElementNS(ns,"text");r.setAttribute("x",x);r.setAttribute("y",y);r.setAttribute("width","150");r.setAttribute("height","36");r.setAttribute("rx","5");if(n.kind==="activity")r.setAttribute("class","activity");t.setAttribute("x",x+7);t.setAttribute("y",y+23);t.textContent=n.label.slice(0,20);g.append(r,t);g.addEventListener("click",()=>{$("lineage-id").value=n.id;});svg.append(g);}
  out.append(svg);if(data.nodes.length>80){const p=document.createElement("p");p.textContent="Graph preview limited to 80 nodes; table shows all returned records.";out.append(p);}
  table($("graph-table"),["Node ID","Type","Label","Outgoing edges"],data.nodes.map(n=>({id:n.id,cells:[n.id,n.kind,n.label,data.edges.filter(e=>e.source===n.id).map(e=>e.relation+" ["+e.evidence+"] → "+e.target).join("\n")]})),async id=>{$("lineage-id").value=id;});
}
async function claims(){show("claims-output",{claims:await call("records",{kind:"claim"}),reviews:await call("records",{kind:"review"})});show("review-queue",await call("review_queue"));}
async function runs(){show("runs-output",{observed_or_imported:await call("records",{kind:"run"}),external:await call("records",{kind:"external_run"})});}
async function caps(){show("capability-output",await call("capabilities"));}
async function refresh(){if(!project)return;if(active==="artifacts")await catalog();else if(active==="protocol")await protocols();else if(active==="provenance")await graph();else if(active==="claims"){await protocols();await claims();}else if(active==="activities")await runs();else if(active==="capabilities")await caps();else if(active==="gallery")await gallery();}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);}
async function original(id,name){const r=await request("/api/download?"+new URLSearchParams({project,id}));download(await r.blob(),name||id+".bin");}
document.querySelectorAll("nav button").forEach(b=>b.addEventListener("click",()=>perform(async()=>{active=b.dataset.tab;document.querySelectorAll(".panel").forEach(p=>p.hidden=p.id!==active);document.querySelectorAll("nav button").forEach(x=>x.classList.toggle("active",x===b));await refresh();})));
document.querySelector('nav button[data-tab="artifacts"]').classList.add("active");
$("projects").addEventListener("change",()=>perform(async()=>{project=value("projects");await projects(project);}));
form("new-project",async()=>{const p=await api("project_new",{title:value("project-title")});$("project-title").value="";await projects(p.id);});
click("checkpoint-project",async()=>{await call("project_checkpoint",{expected_revision:revision});await projects(project);});
click("diff-project",async()=>show("project-diff",await call("revision_diff",{before:value("revision-before"),after:value("revision-after")})));
async function manifestDownload(kind,id=""){const r=await request("/api/manifest?"+new URLSearchParams({project,kind,id}));download(await r.blob(),kind+"-manifest.json");}
click("artifact-manifest",()=>manifestDownload("artifact",value("artifact-id")));
click("claim-manifest",()=>manifestDownload("claim",value("claim-id")));
click("run-manifest",()=>manifestDownload("run",value("rerun-id")));
click("project-manifest",()=>manifestDownload("project"));
form("edit-project",async()=>{await api("project_edit",{id:project,expected_revision:revision,title:value("rename-title"),archived:$("archive-project").checked});await projects(project);});
form("upload",async()=>{const f=$("artifact-file").files[0];if(!f)throw Error("Select file");const r=await request("/api/upload?"+new URLSearchParams({project,name:f.name,format:value("artifact-format"),schema:value("artifact-schema")}),{method:"POST",body:f});const a=await r.json();$("artifact-id").value=a.id;await catalog();await inspect();});
form("search",()=>catalog());click("rebuild-index",async()=>{const r=await call("search_rebuild");$("index-state").textContent=r.index+" · "+r.freshness;});click("next-page",()=>catalog(cursor||""));
click("inspect",inspect);click("verify",async()=>show("artifact-detail",await call("verify",{id:value("artifact-id")})));click("download",()=>original(value("artifact-id")));
form("metadata-form",async()=>{const a=await rawCall("metadata",'"old_id":'+JSON.stringify(value("artifact-id"))+',"metadata":'+value("metadata-json"));$("artifact-id").value=a.id;await catalog();await inspect();});
form("collection-form",async()=>{const r=await call("collection",{title:value("collection-title"),ids:lines("collection-ids")});show("artifact-detail",r);});
form("preview-form",preview);
click("normalize-csv",async()=>{if(!value("table-spec").trim())throw Error("Declared schema required");const r=await call("normalize_csv",{id:value("artifact-id"),spec:parse("table-spec")});$("artifact-id").value=r.id;await catalog();await inspect();await preview();});
form("protocol-form",async()=>{const fields=parse("protocol-json");const p=await call("protocol_save",{...fields,expected_revision:protocolHead||revision,question:value("question"),frozen:$("freeze").checked});await protocols();$("protocol-id").value=p.id;});
form("observation-form",async()=>{const text=value("observation-json").trim();if(!text.startsWith("{"))throw Error("Observation object required");const r=await rawCall("observe",'"observation":{"protocol":'+JSON.stringify(value("protocol-id"))+','+text.slice(1));await protocols();show("observations",r);});
form("deviation-form",async()=>{await call("deviation",{protocol_id:value("protocol-id"),author:value("deviation-author"),note:value("deviation-note")});await protocols();});
form("node-form",async()=>{await call("node",{id:value("node-id"),kind:value("node-kind"),label:value("node-label"),external:value("node-kind")==="external"});await graph();});
form("edge-form",async()=>{await call("edge",{edge:{source:value("edge-source"),target:value("edge-target"),relation:value("edge-relation"),evidence:"user_declared"}});await graph();});
click("refresh-graph",graph);form("lineage-form",async()=>show("lineage-output",await call("lineage",{id:value("lineage-id"),reverse:$("ancestors").checked})));
form("claim-form",async()=>{const c=parse("claim-json");if(!c.protocol)c.protocol=value("protocol-id");const r=await call("claim",{claim:c});$("claim-id").value=r.id;await claims();});
form("review-form",async()=>{await call("review",{id:value("claim-id"),expected_revision:value("claim-id"),reviewer:value("reviewer"),note:value("review-note")});await claims();});
click("claim-findings",async()=>show("findings",await call("claim_findings",{id:value("claim-id")})));
const presets={summary:{values:[1,2,3,4,5]},column_summary:{rows:[{x:1},{x:2}],column:"x"},least_squares:{x:[0,1,2,3,4],y:[1,3,5,7,9]},trapezoid:{x:[0,1,2,3],y:[0,2,4,6]},normal_sample:{seed:7,n:12},residuals:{candidate:[1,2],reference:[1,1]}};
$("operation").addEventListener("change",()=>{$("parameters").value=JSON.stringify(presets[value("operation")],null,2);});
async function poll(){if(!job)return;try{const r=await(await request("/api/job?"+new URLSearchParams({id:job}))).json();show("job-output",r);if(r.status==="running"){setTimeout(poll,250);return;}job=null;$("run-button").disabled=false;$("cancel").disabled=true;$("approve").checked=false;await runs();status("Reference attempt: "+r.status);}catch(e){status(e.message);job=null;$("run-button").disabled=false;$("cancel").disabled=true;}}
form("run-form",async()=>{if(!$("approve").checked)throw Error("Approval required");const body='{"project":'+JSON.stringify(project)+',"operation":'+JSON.stringify(value("operation"))+',"parameters":'+value("parameters")+',"inputs":'+JSON.stringify(lines("run-inputs"))+',"approved":true}';const r=await(await request("/api/job",{method:"POST",body})).json();job=r.id;$("run-button").disabled=true;$("cancel").disabled=false;show("job-output",r);setTimeout(poll,200);});
click("rerun",async()=>{if(!$("approve").checked)throw Error("Explicit approval required");if(job)throw Error("Attempt already active");const r=await(await request("/api/job",{method:"POST",body:JSON.stringify({project,rerun_id:value("rerun-id"),approved:true})})).json();job=r.id;$("run-button").disabled=true;$("cancel").disabled=false;show("job-output",r);setTimeout(poll,200);});
click("cancel",async()=>{if(job)await request("/api/cancel",{method:"POST",body:JSON.stringify({id:job})});});
form("compare-form",async()=>show("comparison-output",await call("compare",{candidate:value("candidate"),reference:value("reference"),policy:{atol:Number(value("atol")),rtol:Number(value("rtol"))}})));
form("external-form",async()=>{const f=$("external-file").files[0];if(f.size>2*1024*1024)throw Error("Manifest too large");show("job-output",await(await request("/api/manifest?"+new URLSearchParams({project,kind:"run"}),{method:"POST",body:f})).json());await runs();});
form("capability-form",async()=>{const f=$("descriptor-file").files[0];if(f.size>2*1024*1024)throw Error("Descriptor too large");await request("/api/manifest?"+new URLSearchParams({project,kind:"descriptor"}),{method:"POST",body:f});await caps();});click("refresh-capabilities",caps);
form("plot-form",async()=>show("plot-output",await rawCall("plot",value("plot-json").trim().slice(1,-1))));
form("report-form",async()=>{const r=await call("report",{title:value("report-title"),sections:parse("report-sections")});reportId=r.html;show("report-output",r);$("report-download").disabled=false;});
click("report-download",()=>original(reportId,"research-report.html"));
click("export-bundle",async()=>{const r=await request("/api/bundle?action=export",{method:"POST",body:JSON.stringify({project})});download(await r.blob(),"research-project.zip");});
form("bundle-form",async e=>{const f=$("bundle-file").files[0],action=e.submitter.value;const r=await(await request("/api/bundle?"+new URLSearchParams({action}),{method:"POST",body:f})).json();show("bundle-output",r);if(action==="import"&&r.id)await projects(r.id);});
async function gallery(){if(!examples.length){examples=await api("gallery_list");$("example-select").replaceChildren(...examples.map(e=>option(e.id,e.id+" · "+e.title)));}}
click("load-example",async()=>{const r=await api("gallery_load",{id:value("example-select")});show("example-output",r);await projects(r.project.id);if(r.operation){$("operation").value=r.operation;$("parameters").value=JSON.stringify(r.parameters,null,2);}});
perform(()=>projects());
