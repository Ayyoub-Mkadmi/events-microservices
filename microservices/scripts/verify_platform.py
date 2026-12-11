"""Live full-platform acceptance and reversible fault checks; never removes volumes."""
import concurrent.futures
import datetime
from decimal import Decimal
import json
import pathlib
import subprocess
import time
import uuid
import verify as api

ROOT=api.ROOT
report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"checks":[],"fixtures":{}}
def check(name,valid,details=None):
    report["checks"].append({"name":name,"passed":bool(valid),"details":details})
    print(("PASS " if valid else "FAIL ")+name,flush=True)
    if not valid:raise AssertionError(name)
def call(name,path,method="GET",body=None,expected=200,auth=True):
    status,data=api.request("/api"+path,method,body,auth=auth)
    check(name,status==expected,{"httpStatus":status})
    return data
def compose(*args):
    result=subprocess.run(["docker","compose","-f",str(ROOT/"compose.yml"),*args],
                          capture_output=True,text=True,timeout=180)
    if result.returncode:raise RuntimeError("Owned Compose operation failed: "+args[0])
    return result.stdout
def event(title,capacity=3):
    return call("Create event "+title,"/events","POST",{"title":title,"startsOn":"2027-01-10","endsOn":"2027-01-11","capacity":capacity},201)
def scenario():
    run="Validation-"+uuid.uuid4().hex[:8]
    for route in ["/events","/logistics/resources","/feedback","/statistics/live"]:
        call("Anonymous request rejected "+route,route,expected=401,auth=False)
    p=call("Create first participant","/participants","POST",{"nom":run,"prenom":"Amal"},201)
    other=call("Create second participant","/participants","POST",{"nom":run,"prenom":"Nour"},201)
    report["fixtures"].update({"participantId":p["id"],"otherParticipantId":other["id"]})
    found=call("Search directory case-insensitively","/participants?q="+run.lower()+"&size=1")
    check("Directory search gives stable pagination",found["totalElements"]==2 and len(found["content"])==1 and found["totalPages"]==2)
    call("Reject unbounded directory requests","/participants?size=51",expected=400)
    e=event(run,1);eid=e["id"];report["fixtures"]["eventId"]=eid
    call("Reject inverted event dates","/events","POST",{"title":"Invalid","startsOn":"2027-01-11","endsOn":"2027-01-10","capacity":1},400)
    call("Event detail reflects capacity","/events/"+eid)
    def register(pid):
        return api.request("/api/events/"+eid+"/registrations","POST",{"participantId":pid})[0]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        statuses=list(pool.map(register,[p["id"],other["id"]]))
    check("MySQL concurrent registration cannot overbook",sorted(statuses)==[201,409],statuses)
    owner=p if statuses[0]==201 else other
    call("Duplicate registration is rejected","/events/"+eid+"/registrations","POST",{"participantId":owner["id"]},409)
    eligible=call("Eligibility can be read across services","/events/"+eid+"/registrations/"+owner["id"])
    check("Eligibility belongs to the correct participant",eligible["participantId"]==owner["id"])
    e2=event(run+"-second",3)
    resource=call("Create logistics resource","/logistics/resources","POST",{"description":run+" chairs","unitPrice":4.15,"stock":3},201)
    rid=resource["id"];report["fixtures"]["resourceId"]=rid
    reservation=call("Reserve logistics for actual event","/logistics/reservations","POST",{"eventId":eid,"resourceId":rid,"quantity":2},201)
    report["fixtures"]["reservationId"]=reservation["id"]
    check("Reservation uses exact decimal price",Decimal(str(reservation["total"]))==Decimal("8.30"))
    call("Reject insufficient remaining stock","/logistics/reservations","POST",{"eventId":e2["id"],"resourceId":rid,"quantity":2},409)
    call("Cannot lower stock below active bookings","/logistics/resources/"+rid,"PUT",{"description":run+" chairs","unitPrice":9.99,"stock":1},409)
    call("Catalog price may change without rewriting history","/logistics/resources/"+rid,"PUT",{"description":run+" chairs","unitPrice":9.99,"stock":3})
    history=call("Read reservation price snapshot","/logistics/reservations?eventId="+eid)
    item=next(r for r in history["content"] if r["id"]==reservation["id"])
    check("Previously reserved cost remains unchanged",Decimal(str(item["unitPrice"]))==Decimal("4.15") and Decimal(str(item["total"]))==Decimal("8.30"))
    call("Reject out-of-range feedback","/feedback","POST",{"eventId":eid,"participantId":owner["id"],"rating":6,"comment":"Invalid"},400)
    ineligible=other if owner["id"]==p["id"] else p
    call("Unregistered participant cannot publish","/feedback","POST",{"eventId":eid,"participantId":ineligible["id"],"rating":4,"comment":"No registration"},404)
    feedback=call("Registered participant publishes feedback","/feedback","POST",{"eventId":eid,"participantId":owner["id"],"rating":4,"comment":run+" — organisation claire"},201)
    report["fixtures"]["feedbackId"]=feedback["id"]
    call("Duplicate feedback is a conflict","/feedback","POST",{"eventId":eid,"participantId":owner["id"],"rating":5,"comment":"Duplicate"},409)
    call("Feedback can be edited","/feedback/"+feedback["id"],"PUT",{"rating":5,"comment":run+" — excellent"})
    actual=call("Compute distributed dashboard","/statistics/live")
    summaries=[call("Read authoritative "+name+" summary",path) for name,path in [
        ("event","/events/summary"),("participant","/participants/summary"),("logistics","/logistics/summary"),("feedback","/feedback/summary")]]
    check("Dashboard agrees with every owning service",
          actual["events"]==summaries[0]["events"] and actual["registrations"]==summaries[0]["registrations"]
          and actual["participants"]==summaries[1]["participants"]
          and Decimal(str(actual["reservedCost"]))==Decimal(str(summaries[2]["reservedCost"]))
          and actual["feedback"]==summaries[3]["feedback"] and actual["averageRating"]==summaries[3]["averageRating"])
    snapshot=call("Persist independent statistics snapshot","/statistics/snapshots","POST",expected=201)
    report["fixtures"]["snapshotId"]=snapshot["id"]
    count=call("Read snapshot count before fault","/statistics/snapshots?size=1")["totalElements"]
    try:
        compose("stop","feedback-db")
        call("Local database failure is explicit","/feedback?size=1",expected=503)
        call("Unavailable source does not produce false live statistics","/statistics/live",expected=503)
        saved=call("Saved snapshot survives another service database outage","/statistics/snapshots/"+snapshot["id"])
        check("Snapshot content remains stable during failure",saved==snapshot)
        call("Failed collection is not saved as a snapshot","/statistics/snapshots","POST",expected=503)
        after=call("Read snapshot count during source failure","/statistics/snapshots?size=1")["totalElements"]
        check("No partial snapshot was persisted",count==after)
    finally:
        compose("start","feedback-db")
        api.eventually("http://127.0.0.1:18086/actuator/health",lambda s,d:s==200 and d.get("status")=="UP",seconds=120,auth=False)
    api.eventually("/api/statistics/live",lambda s,d:s==200 and "events" in d,seconds=120)
    check("Live statistics recover after restoring the source",True)
    compose("up","-d","--no-deps","--force-recreate","--no-build","--pull","never","statistics-service")
    api.eventually("http://127.0.0.1:18087/actuator/health",lambda s,d:s==200 and d.get("status")=="UP",seconds=180,auth=False)
    restored=call("Read snapshot after statistics container recreation","/statistics/snapshots/"+snapshot["id"])
    check("Independent statistics database survives service recreation",restored==snapshot)
    for name,schema in [("participant","participants"),("role","roles"),("event","event"),("logistics","logistics"),("feedback","feedback"),("statistics","statistics")]:
        cid=compose("ps","-q",name+"-db").strip()
        result=subprocess.run(["docker","exec",cid,"sh","-c",
            'MYSQL_PWD="$MYSQL_PASSWORD" mysql --protocol=TCP -h 127.0.0.1 -u"$MYSQL_USER" -N -e "SHOW DATABASES"'],
            capture_output=True,text=True,timeout=15)
        visible=set(result.stdout.split())
        check("Database ownership isolated: "+name,result.returncode==0 and schema in visible
              and not (visible&({"participants","roles","event","logistics","feedback","statistics"}-{schema})),
              {"visibleSchemas":sorted(visible)})
    # Trace a real fan-out through the independent summary producers.
    api.eventually("/api/statistics/live",lambda s,d:s==200 and "events" in d,seconds=120)
    expected_services={"statistics-service","event-service","participant-service","logistics-service","feedback-service"}
    def distributed_trace(status,traces):
        return status==200 and any(expected_services.issubset({
            span.get("localEndpoint",{}).get("serviceName") for span in trace}) for trace in (traces or []))
    api.eventually("http://127.0.0.1:19411/api/v2/traces?serviceName=statistics-service&limit=100",
                   distributed_trace,seconds=45,auth=False)
    check("Statistics trace crosses five real business services",True)
    # Read real Axon history for a fixture created by the role acceptance suite.
    fixture=json.loads((ROOT/".local/acceptance.json").read_text(encoding="utf-8"))
    h=call("Read actual Axon role history","/queries/roles/"+fixture["participantId"]+"/history?size=1")
    check("Axon history has a genuine timestamp and cursor",
          h["content"][0]["type"]=="RoleRegistered" and h["content"][0]["timestamp"] and h["nextAfter"]==0 and h["hasMore"])
    # Only our own fixtures are changed; preserve historical snapshots and immutable events.
    call("Release own logistics reservation","/logistics/reservations/"+reservation["id"],"DELETE",expected=204)
    call("Remove own feedback","/feedback/"+feedback["id"],"DELETE",expected=204)
    call("Remove own event registration","/events/"+eid+"/registrations/"+owner["id"],"DELETE",expected=204)
    call("Archive own unreserved resource","/logistics/resources/"+rid,"DELETE",expected=204)
    call("Cancel own event without deleting its history","/events/"+eid,"DELETE",expected=204)
    call("Cancelled events reject new registrations","/events/"+eid+"/registrations","POST",{"participantId":owner["id"]},409)
    call("Cancel secondary validation event","/events/"+e2["id"],"DELETE",expected=204)
    report["status"]="PASSED"

if __name__=="__main__":
    try:scenario()
    except Exception as failure:
        report["status"]="FAILED";report["error"]=type(failure).__name__+": "+str(failure)
        raise
    finally:
        path=ROOT/".local/platform-acceptance.json";path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

