"""Capture the actual authenticated Sonar dashboard; never substitutes a rendered mock."""
import datetime
import hashlib
import json
import pathlib
import re
from playwright.sync_api import sync_playwright,expect
import quality_sonar as quality

ROOT=quality.ROOT
OUT=ROOT/"docs/evidence/screenshots"
def main(label):
    report=json.loads((quality.LOCAL/(label+"-analysis.json")).read_text(encoding="utf-8"))
    if report["computeTask"]["status"]!="SUCCESS":raise RuntimeError("No successful compute task")
    OUT.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="msedge",headless=True)
        page=browser.new_page(viewport={"width":1600,"height":1100},device_scale_factor=1)
        response=page.goto(quality.HOST+"/sessions/new",wait_until="domcontentloaded",timeout=60000)
        if response.status!=200:raise RuntimeError("Sonar login page unavailable")
        page.locator('input[name="login"],input#login').first.fill("admin")
        page.locator('input[type="password"]').first.fill(quality.credentials()["password"])
        page.get_by_role("button",name=re.compile("Log in|Log In|Se connecter")).click()
        page.wait_for_timeout(1000)
        page.goto(quality.HOST+"/dashboard?id="+quality.PROJECT,wait_until="domcontentloaded",timeout=60000)
        expect(page.get_by_text("Agora Microservices",exact=False).first).to_be_visible(timeout=30000)
        page.wait_for_timeout(5000)
        overall=page.get_by_text("Overall Code",exact=True)
        if overall.count():
            overall.first.click()
            expect(page.get_by_text("Maintainability",exact=True).first).to_be_visible(timeout=15000)
            page.wait_for_timeout(1500)
        if page.locator('input[type="password"]').count():
            raise RuntimeError("Authenticated dashboard not reached")
        name="sonar-"+label
        path=OUT/(name+".png")
        page.screenshot(path=str(path),full_page=True)
        proof={"page":name,"url":page.url,"capturedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"analysisId":report["computeTask"]["analysisId"],
               "qualityGate":report["qualityGate"]["status"],"authenticBrowserCapture":True,
               "reviewStatus":"PENDING_VISUAL_REVIEW"}
        (quality.LOCAL/(label+"-capture.json")).write_text(json.dumps(proof,indent=2),encoding="utf-8")
        browser.close()
        print("Captured actual authenticated Sonar dashboard:",name,flush=True)
if __name__=="__main__":
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else "final")

