"""Read installed distribution metadata and hash installed license files; no redistribution."""
import importlib.metadata as md
import hashlib
import json
from pathlib import Path
out=[]
for d in sorted(md.distributions(),key=lambda d:(d.metadata.get("Name") or "").lower()):
    name=d.metadata.get("Name") or "unknown"
    expression=d.metadata.get("License-Expression")
    classifiers=[s for s in d.metadata.get_all("Classifier",[]) if s.startswith("License ::")]
    declared=d.metadata.get("License") or ""
    paths=[]
    for f in d.files or []:
        parts=[p.lower() for p in f.parts]
        if "licenses" not in parts and not f.name.lower().startswith(("license","copying","notice")):continue
        p=Path(d.locate_file(f))
        if p.is_file() and p.stat().st_size<=4*1024**2:paths.append({"path":str(f).replace("\\","/"),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    out.append({"name":name,"version":d.version,"expression":expression,"declared_license":declared[:512] or None,"classifiers":classifiers,"license_files":paths,"interpretation":"metadata only; not a legal compatibility determination"})
print(json.dumps(out,ensure_ascii=True,separators=(",",":")))
