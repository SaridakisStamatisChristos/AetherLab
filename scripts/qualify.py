"""Native clean-wheel and offline runtime qualification; acquisition precedes runtime."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import venv

for stream in (sys.stdout,sys.stderr):
    if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8",errors="backslashreplace")
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"qualification-evidence"
OUT.mkdir(exist_ok=True)
def cmd(args,cwd=None,env=None,capture=False):
    print("COMMAND",ascii([str(x) for x in args]),flush=True)
    result=subprocess.run([str(x) for x in args],cwd=cwd,env=env,check=False,text=True,capture_output=capture,encoding="utf-8",errors="replace")
    if capture:
        print(result.stdout,flush=True)
        if result.stderr:print(result.stderr,file=sys.stderr,flush=True)
    result.check_returncode()
    return result.stdout
def main():
    os.environ["PYTHONUTF8"]="1"
    with tempfile.TemporaryDirectory(prefix="AetherLab native Ω ") as td:
        root=Path(td);dist=root/"dist";wheelhouse=root/"wheelhouse";dist.mkdir();wheelhouse.mkdir()
        constraints=ROOT/"constraints.txt"
        cmd([sys.executable,"-m","pip","wheel","--no-deps","--wheel-dir",dist,ROOT])
        wheel=next(dist.glob("aetherlab-*.whl"));wheel_hash=hashlib.sha256(wheel.read_bytes()).hexdigest()
        cmd([sys.executable,"-m","pip","download","--only-binary=:all:","-c",constraints,"--dest",wheelhouse,str(wheel)+"[test]"])
        if not list(wheelhouse.glob("aetherlab-*.whl")):
            import shutil
            shutil.copyfile(wheel,wheelhouse/wheel.name)
        envpath=root/"venv";venv.EnvBuilder(with_pip=True).create(envpath)
        binpath=envpath/("Scripts" if os.name=="nt" else "bin")
        py=binpath/("python.exe" if os.name=="nt" else "python")
        cli=binpath/("aetherlab.exe" if os.name=="nt" else "aetherlab")
        env=dict(os.environ);env.pop("PYTHONPATH",None)
        env.update(PYTHONUTF8="1",PIP_NO_INDEX="1",PIP_DISABLE_PIP_VERSION_CHECK="1")
        cmd([py,"-m","pip","install","--no-index","--find-links",wheelhouse,"-c",constraints,"aetherlab[test]"],cwd=root,env=env)
        cmd([py,"-m","pip","check"],cwd=root,env=env)
        inventory=json.loads(cmd([py,"-m","pip","list","--format=json"],cwd=root,env=env,capture=True))
        (OUT/"dependencies.json").write_text(json.dumps(inventory,indent=2),encoding="utf-8")
        licenses=json.loads(cmd([py,ROOT/"scripts"/"license_inventory.py"],cwd=root,env=env,capture=True))
        (OUT/"licenses.json").write_text(json.dumps(licenses,indent=2),encoding="utf-8")
        cmd([py,"-m","playwright","install",*(["--with-deps"] if os.name!="nt" else []),"chromium"],cwd=root,env=env)
        env.update(PYTHONPATH=str(ROOT/"scripts"/"offline_guard"),AETHERLAB_OFFLINE="1",AETHERLAB_BROWSER="1",AETHERLAB_ASSETS=str(OUT),OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
        location=cmd([py,"-c","import aetherlab,sys,pathlib,socket; p=pathlib.Path(aetherlab.__file__).resolve(); assert p.is_relative_to(pathlib.Path(sys.prefix).resolve()), (str(p), str(pathlib.Path(sys.prefix).resolve())); print(p); exec('try:\\n socket.getaddrinfo(\\\"example.invalid\\\",80)\\nexcept OSError as e:\\n assert \\\"qualification guard\\\" in str(e)\\nelse:\\n raise AssertionError(\\\"guard absent\\\")')"],cwd=root,env=env,capture=True).strip()
        doctor=json.loads(cmd([cli,"doctor","--json"],cwd=root,env=env,capture=True))
        workspace=root/"work space Ω"
        cmd([cli,"workspace","init","--workspace",workspace],cwd=root,env=env)
        p=json.loads(cmd([cli,"project","new","--workspace",workspace,"--title","Qualification"],cwd=root,env=env,capture=True))
        shown=json.loads(cmd([cli,"project","show",p["id"],"--workspace",workspace],cwd=root,env=env,capture=True))
        assert shown==p
        # Compare actual CLI project serialization with installed SDK.
        sdk=json.loads(cmd([py,"-c","import sys; from aetherlab import Workspace; w=Workspace.open(sys.argv[1]); print(w.project(sys.argv[2]).model_dump_json()); w.close()",workspace,p["id"]],cwd=root,env=env,capture=True))
        assert sdk==p
        result={"sha":os.environ.get("GITHUB_SHA"),"platform":platform.platform(),"python":sys.version,"wheel":wheel.name,"wheel_sha256":wheel_hash,"installed_location":location,"doctor":doctor,"dependencies":inventory,"license_inventory":licenses,"cli_sdk_parity":True,"offline_guard":"Python loopback-only sockets and browser interception; no OS sandbox","test_status":"running"}
        try:
            cmd([py,"-m","pytest","-q","-s","--import-mode=importlib",ROOT/"tests","--junitxml",OUT/"junit.xml"],cwd=root,env=env)
            result["test_status"]="pass"
        except subprocess.CalledProcessError:
            result["test_status"]="fail";raise
        finally:
            (OUT/"qualification.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
            print("QUALIFICATION_JSON:"+json.dumps(result,ensure_ascii=True,separators=(",",":")),flush=True)

if __name__=="__main__":main()
