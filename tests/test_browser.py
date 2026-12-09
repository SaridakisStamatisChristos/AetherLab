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
                shot=page.screenshot(type="jpeg",quality=65,full_page=True)
                if os.environ.get("AETHERLAB_ASSETS"):
                    p=Path(os.environ["AETHERLAB_ASSETS"]);p.mkdir(parents=True,exist_ok=True)
                    (p/"artifact-explorer.jpg").write_bytes(shot)
                    print("ASSET:artifact-explorer.jpg:"+hashlib.sha256(shot).hexdigest()+":"+base64.b64encode(shot).decode())
                page.locator('nav button[data-tab="protocol"]').click()
                page.locator("#question").fill("Does the line fit?")
                page.locator("#freeze").check();page.locator("#protocol-form button").click()
                expect(page.locator("#protocol-id")).to_have_value(re.compile(r"^[0-9a-f]{32}$"))
                page.locator('nav button[data-tab="activities"]').click()
                page.locator("#operation").select_option("least_squares");page.locator("#approve").check()
                page.locator("#run-button").click()
                expect(page.locator("#job-output")).to_contain_text("completed",timeout=60000)
                assert "completed" in page.locator("#job-output").inner_text()
                page.locator('nav button[data-tab="reports"]').click();page.locator("#plot-form button").click()
                expect(page.locator("#plot-output")).to_contain_text("raw_digest")
                page.locator("#report-form button").click()
                expect(page.locator("#report-download")).to_be_enabled()
                with page.expect_download() as downloaded:page.locator("#report-download").click()
                assert Path(downloaded.value.path()).read_bytes().startswith(b"<!doctype html>")
                with page.expect_download() as downloaded:page.locator("#export-bundle").click()
                from aetherlab.bundles import verify
                assert verify(downloaded.value.path())["status"]=="verified_integrity"
                assert not foreign and not errors,(foreign,errors)
                browser.close()
        finally:s.shutdown();t.join();s.close_jobs();s.server_close()
