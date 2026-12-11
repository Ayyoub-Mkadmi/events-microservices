"""Wait for actual Gateway routing, not only container health, after discovery propagation."""
import datetime
import json
import verify as api

for port in [18888,18761,18080,18081,18082,18083,18084,18085,18086,18087]:
    api.eventually(f"http://127.0.0.1:{port}/actuator/health",lambda status,data:
                   status == 200 and data["status"] == "UP",seconds=180,auth=False)
api.eventually("/api/catalogue/roles",lambda status,data: status == 200 and data is not None
               and set(data) == {"INVITE","ORGANISATEUR","SERVEUR","ANIMATEUR"},seconds=120)
for route in ["/api/events?size=1","/api/logistics/resources?size=1","/api/feedback?size=1","/api/statistics/snapshots?size=1"]:
    api.eventually(route,lambda status,data:status==200 and "content" in data,seconds=120)
result={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PASSED",
        "applicationHealthEndpoints":10,"gatewayRoutesRoleService":True}
destination=api.ROOT/".local/startup-readiness.json"
destination.parent.mkdir(exist_ok=True)
destination.write_text(json.dumps(result,indent=2),encoding="utf-8")
print("PASS Ten applications healthy and authenticated Gateway routing ready",flush=True)
