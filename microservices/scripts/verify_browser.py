"""Real Edge end-to-end verification of the unified French application."""
import datetime
import hashlib
import json
import pathlib
import uuid
from playwright.sync_api import sync_playwright,expect
import verify as api

ROOT=api.ROOT
OUT=ROOT.parent/"docs/evidence/screenshots"
report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"checks":[],"screenshots":[],"browserErrors":[]}
def check(name,valid,details=None):
    report["checks"].append({"name":name,"passed":bool(valid),"details":details})
    print(("PASS " if valid else "FAIL ")+name,flush=True)
    if not valid:raise AssertionError(name)
def main():
    fixture={};report["fixtures"]=fixture;run="Agora-UI-"+uuid.uuid4().hex[:7]
    with sync_playwright() as p:
        browser=p.chromium.launch(channel="msedge",headless=True)
        context=browser.new_context(viewport={"width":1600,"height":1050},device_scale_factor=1)
        page=context.new_page();page.on("pageerror",lambda error:report["browserErrors"].append(str(error)))
        response=page.goto("http://localhost:18080",wait_until="domcontentloaded")
        check("Unified application loads",response.status==200 and page.title().startswith("Agora"))
        page.locator("#password").fill(api.ENV["DEMO_PASSWORD"])
        def action(name,selector,path,method="POST",expected=201):
            with page.expect_response(lambda r: r.request.method==method and r.url.split("?")[0].endswith("/api"+path),timeout=60000) as pending:
                page.locator(selector).click()
            res=pending.value;check(name,res.status==expected,{"httpStatus":res.status})
            expect(page.locator(selector)).to_be_enabled(timeout=60000)
            raw=res.text()
            return json.loads(raw) if raw.strip() else None
        page.locator('[data-tab="people"]').click()
        expect(page.locator("#directoryPage")).to_contain_text("résultat",timeout=30000)
        page.locator("#nom").fill(run);page.locator("#prenom").fill("Amal")
        person=action("Create participant through browser",'#create button',"/participants")
        fixture["participantId"]=person["id"]
        expect(page.locator("#participant")).to_have_value(person["id"])
        check("Created participant is selected by name",run in page.locator("#selectedPerson").inner_text())
        action("Register Axon role from browser","#register","/commands/roles/"+person["id"],expected=202)
        page.locator("#role").select_option("SERVEUR")
        action("Assign role from browser","#assign","/commands/roles/"+person["id"],method="PUT",expected=202)
        api.eventually("/api/queries/roles/"+person["id"],lambda s,d:s==200 and d.get("tache")=="SERVEUR",seconds=30)
        action("Read role projection from browser","#read","/queries/roles/"+person["id"],method="GET",expected=200)
        expect(page.locator("#output")).to_contain_text("SERVEUR")
        action("Inspect real Axon event history","#history","/queries/roles/"+person["id"]+"/history",method="GET",expected=200)
        expect(page.locator("#historyRows")).to_contain_text("RoleAssigned")
        check("Browser displays immutable role facts",page.locator("#historyRows tr").count()==2)
        def shot(name,tab):
            page.locator("#password").fill("")
            page.screenshot(path=str(OUT/(name+".png")),full_page=True)
            report["screenshots"].append({"page":name,"tab":tab,"url":page.url,
                "capturedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "sha256":hashlib.sha256((OUT/(name+".png")).read_bytes()).hexdigest()})
            page.locator("#password").fill(api.ENV["DEMO_PASSWORD"])
        OUT.mkdir(parents=True,exist_ok=True)
        shot("platform-participants-history","people")
        page.locator('[data-tab="events"]').click()
        page.locator("#eventTitle").fill(run+" Forum")
        page.locator("#eventStart").fill("2027-02-01");page.locator("#eventEnd").fill("2027-02-02")
        page.locator("#eventCapacity").fill("5")
        event=action("Create event through browser",'#eventForm button.primary',"/events")
        fixture["eventId"]=event["id"]
        expect(page.locator("#contextEvent")).to_have_value(event["id"])
        page.locator("#registrationPerson").select_option(person["id"])
        action("Register the selected participant",'#registrationForm button.primary',"/events/"+event["id"]+"/registrations")
        expect(page.locator("#registrationRows")).to_contain_text(run)
        check("Browser displays event registration",True)
        shot("platform-events-registrations","events")
        page.locator('[data-tab="logistics"]').click()
        page.locator("#resourceDescription").fill(run+" Chaises")
        page.locator("#resourcePrice").fill("4.25");page.locator("#resourceStock").fill("10")
        resource=action("Create logistics catalog resource",'#resourceForm button.primary',"/logistics/resources")
        fixture["resourceId"]=resource["id"]
        page.locator("#reservationResource").select_option(resource["id"])
        page.locator("#reservationQuantity").fill("2")
        reservation=action("Reserve stock through browser",'#reservationForm button.primary',"/logistics/reservations")
        fixture["reservationId"]=reservation["id"]
        expect(page.locator("#reservationRows")).to_contain_text("8,50")
        check("Browser displays exact reservation total",reservation["total"]==8.5)
        shot("platform-logistics-reservations","logistics")
        page.locator('[data-tab="feedback"]').click()
        page.locator("#feedbackPerson").select_option(person["id"])
        page.locator("#feedbackRating").select_option("4")
        page.locator("#feedbackComment").fill(run+" : organisation claire et matériel disponible.")
        feedback=action("Publish eligible feedback through browser",'#feedbackForm button.primary',"/feedback")
        fixture["feedbackId"]=feedback["id"]
        expect(page.locator("#feedbackRows")).to_contain_text("4 / 5")
        page.locator("#feedbackRows tr").filter(has_text=run).get_by_role("button",name="Modifier").click()
        page.locator("#feedbackRating").select_option("5")
        action("Edit participant feedback through browser",'#feedbackForm button.primary',"/feedback/"+feedback["id"],method="PUT",expected=200)
        expect(page.locator("#feedbackRows")).to_contain_text("5 / 5")
        check("Browser displays updated feedback",True)
        shot("platform-feedback","feedback")
        page.locator('[data-tab="dashboard"]').click()
        expect(page.locator("#dashboardSource")).to_contain_text("direct",timeout=60000)
        check("Dashboard shows source-derived metrics",page.locator("#kpiEvents").inner_text()!="—")
        snapshot=action("Persist statistics from browser","#dashboardSnapshot","/statistics/snapshots")
        fixture["snapshotId"]=snapshot["id"]
        expect(page.locator("#dashboardSource")).to_contain_text("Relevé enregistré")
        formatted=page.evaluate("v => new Intl.NumberFormat('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2}).format(v)",snapshot["reservedCost"])
        expect(page.locator("#snapshotRows")).to_contain_text(formatted,timeout=10000)
        check("Saved statistics reflect all active reservations",snapshot["reservedCost"]>=8.5)
        shot("platform-dashboard","dashboard")
        page.locator('[data-tab="architecture"]').click()
        check("All ten application instances are documented",page.locator("#serviceRows tr").count()==10)
        shot("platform-architecture","architecture")
        check("No browser JavaScript errors",not report["browserErrors"],report["browserErrors"])
        browser.close()
    # Cleanup only records created by this run; immutable role events and snapshots remain.
    for path in ["/logistics/reservations/"+fixture["reservationId"],"/feedback/"+fixture["feedbackId"],
                 "/events/"+fixture["eventId"]+"/registrations/"+fixture["participantId"],
                 "/events/"+fixture["eventId"],"/logistics/resources/"+fixture["resourceId"]]:
        status,_=api.request("/api"+path,"DELETE")
        check("Own browser fixture cleanup "+path.split("/")[1],status==204)
    report["fixtures"]=fixture;report["status"]="PASSED"

if __name__=="__main__":
    try:main()
    except Exception as error:
        report["status"]="FAILED";report["error"]=type(error).__name__+": "+str(error)
        raise
    finally:
        dest=ROOT/".local/browser-verification.json"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

