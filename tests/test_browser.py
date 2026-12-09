import os
import threading
import base64
import hashlib
from pathlib import Path
import pytest
from aetherlab import Workspace
from aetherlab.workbench import Workbench

@pytest.mark.skipif(os.environ.get("AETHERLAB_BROWSER")!="1",reason="native browser qualification explicitly enabled")
def test_native_browser(tmp_path):
    from playwright.sync_api import sync_playwright,expect
    import re
    import json
    with Workspace.open(tmp_path/"lab") as lab:
        s=Workbench(lab);t=threading.Thread(target=s.serve_forever);t.start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
                foreign=[];errors=[]
                def route(r):
                    if r.request.url.startswith(s.origin+"/") or r.request.url.startswith(("data:","blob:")):r.continue_()
                    else:foreign.append(r.request.url);r.abort()
                page.route("**/*",route);page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(s.origin);page.locator("#project-title").fill("Synthetic calibration laboratory")
                page.locator("#new-project button").click()
                expect(page.locator("#active-title")).to_have_text("Synthetic calibration laboratory")
                page.locator("#artifact-file").set_input_files({"name":"measurements.csv","mimeType":"text/csv","buffer":b"\xef\xbb\xbfid,value,note\n9007199254740993,1.25,a\n9007199254740994,NA,\n"})
                page.locator("#artifact-format").select_option("csv");page.locator("#artifact-schema").fill("table/v1")
                page.locator("#upload button").click()
                expect(page.locator("#artifact-id")).to_have_value(re.compile(r"^[0-9a-f]{64}$"))
                page.locator("#table-spec").fill('{"columns":[{"name":"id","kind":"int64"},{"name":"value","kind":"decimal","null_token":"NA"},{"name":"note","kind":"string"}]}')
                page.get_by_role("button",name="Preview safely",exact=True).click()
                page.get_by_text("9007199254740993",exact=True).wait_for()
                assert page.get_by_text("NULL",exact=True).count()==1
                source_id=page.locator("#artifact-id").input_value()
                with page.expect_download() as downloaded:page.locator("#download").click()
                assert Path(downloaded.value.path()).read_bytes()==b"\xef\xbb\xbfid,value,note\n9007199254740993,1.25,a\n9007199254740994,NA,\n"
                page.locator("#normalize-csv").click()
                expect(page.locator("#artifact-id")).not_to_have_value(source_id)
                expect(page.locator("#preview-output")).to_contain_text("9007199254740993")
                expect(page.locator("#status")).to_have_text("Ready · operation completed")
                normalized_id=page.locator("#artifact-id").input_value()
                def capture(name,full=True):
                    if os.environ.get("AETHERLAB_ASSETS"):
                        shot=page.screenshot(type="jpeg",quality=58,full_page=full)
                        p=Path(os.environ["AETHERLAB_ASSETS"]);p.mkdir(parents=True,exist_ok=True)
                        (p/name).write_bytes(shot)
                        print("ASSET:"+name+":"+hashlib.sha256(shot).hexdigest()+":"+base64.b64encode(shot).decode(),flush=True)
                capture("artifact-explorer.jpg")
                with page.expect_download() as downloaded:page.locator("#artifact-manifest").click()
                m=json.loads(Path(downloaded.value.path()).read_bytes())
                assert m["id"]==normalized_id and m["integrity"]=="verified"
                page.locator('nav button[data-tab="provenance"]').click()
                expect(page.locator("#graph-table")).to_contain_text(source_id)
                page.locator("#lineage-id").fill(normalized_id)
                page.locator("#lineage-form button").click()
                expect(page.locator("#lineage-output")).to_contain_text(source_id)
                capture("provenance-map.jpg",False)
                page.locator('nav button[data-tab="protocol"]').click()
                page.locator("#question").fill("Does the line fit?")
                page.locator("#freeze").check();page.locator("#protocol-form button").click()
                expect(page.locator("#protocol-id")).to_have_value(re.compile(r"^[0-9a-f]{32}$"))
                expect(page.locator("#status")).to_have_text("Ready · operation completed")
                protocol_id=page.locator("#protocol-id").input_value()
                for oid,val in (("support",1),("contrary",2)):
                    page.locator("#observation-json").fill(json.dumps({"id":oid,"logical_unit":oid,"value":val,"unit":None,"artifact":source_id,"acquisition_method":"synthetic"}))
                    page.locator("#observation-form button").click()
                    expect(page.locator("#observations")).to_contain_text(oid)
                    expect(page.locator("#status")).to_have_text("Ready · operation completed")
                page.locator('nav button[data-tab="claims"]').click()
                expect(page.locator("#review-queue")).to_contain_text("ready")
                page.locator("#claim-json").fill(json.dumps({"id":"c1","statement":"Synthetic interpretation","protocol":protocol_id,"links":[{"target":"support","relation":"supports"},{"target":"contrary","relation":"contradicts"}]}))
                page.locator("#claim-form button").click()
                expect(page.locator("#claim-id")).to_have_value("c1")
                expect(page.locator("#review-queue")).to_contain_text("contradicts")
                page.locator("#reviewer").fill("Synthetic reviewer");page.locator("#review-note").fill("Local fixture review, not external peer review.")
                page.locator("#review-form button").click()
                expect(page.locator("#claims-output")).to_contain_text("Synthetic reviewer")
                expect(page.locator("#review-queue")).to_contain_text("reviewed")
                page.locator('nav button[data-tab="activities"]').click()
                page.locator("#operation").select_option("least_squares");page.locator("#approve").check()
                page.locator("#run-button").click()
                expect(page.locator("#job-output")).to_contain_text("completed",timeout=60000)
                completed=json.loads(page.locator("#job-output").inner_text())["result"]
                assert completed["status"]=="completed" and completed["outputs"]
                run_id=completed["id"]
                expect(page.locator("#run-button")).to_be_enabled()
                page.locator('nav button[data-tab="reports"]').click();page.locator("#plot-form button").click()
                expect(page.locator("#plot-output")).to_contain_text("raw_digest")
                plot_id=json.loads(page.locator("#plot-output").inner_text())["id"]
                page.locator("#report-sections").fill(json.dumps([{"kind":"evidence","ref":run_id},{"kind":"figure","ref":plot_id},{"kind":"claim","ref":"c1"},{"kind":"limitations","text":"Synthetic data; not scientific validation."}]))
                page.locator("#report-form button").click()
                expect(page.locator("#report-download")).to_be_enabled()
                with page.expect_download() as downloaded:page.locator("#report-download").click()
                report=Path(downloaded.value.path()).read_bytes()
                assert report.startswith(b"<!doctype html>") and run_id.encode() in report and b"Synthetic interpretation" in report
                with page.expect_download() as downloaded:page.locator("#export-bundle").click()
                from aetherlab.bundles import verify
                bundle=Path(downloaded.value.path())
                assert verify(bundle)["status"]=="verified_integrity"
                old_project=page.locator("#projects").input_value()
                page.locator("#bundle-file").set_input_files(str(bundle))
                page.get_by_role("button",name="Import as new project",exact=True).click()
                expect(page.locator("#projects")).not_to_have_value(old_project)
                expect(page.locator("#status")).to_have_text("Ready · operation completed")
                new_project=page.locator("#projects").input_value()
                assert lab.read_artifact(new_project,source_id)==b"\xef\xbb\xbfid,value,note\n9007199254740993,1.25,a\n9007199254740994,NA,\n"
                assert lab.record(new_project,"run",run_id)["evidence"]=="imported_unverified"
                assert not foreign and not errors,(foreign,errors)
                browser.close()
        finally:s.shutdown();t.join();s.close_jobs();s.server_close()
