import json
import threading
import urllib.request
import urllib.error
import pytest
from aetherlab import Workspace
from aetherlab.workbench import Workbench

def test_loopback_auth_and_parity(tmp_path):
    with Workspace.open(tmp_path) as lab:
        s=Workbench(lab);thread=threading.Thread(target=s.serve_forever);thread.start()
        try:
            def post(op,args,token=s.token,origin=s.origin,host=s.authority):
                data=json.dumps({"operation":op,"args":args}).encode()
                req=urllib.request.Request(s.origin+"/api/call",data=data,headers={"X-AetherLab-Token":token,"Origin":origin,"Host":host,"Content-Type":"application/json"})
                return json.load(urllib.request.urlopen(req,timeout=5))
            with pytest.raises(urllib.error.HTTPError) as e:post("projects",{},token="bad")
            assert e.value.code==403
            with pytest.raises(urllib.error.HTTPError) as e:post("projects",{},origin="https://evil.invalid")
            assert e.value.code==403
            with pytest.raises(urllib.error.HTTPError) as e:post("projects",{},host="evil.invalid")
            assert e.value.code==403
            p=post("project_new",{"title":"<script>Ω</script>"})
            assert lab.project(p["id"]).title=="<script>Ω</script>"
            assert post("project",{"project":p["id"]})==p
            page=urllib.request.urlopen(s.origin).read()
            assert b"__SESSION_TOKEN__" not in page
        finally:s.shutdown();thread.join();s.close_jobs();s.server_close()
