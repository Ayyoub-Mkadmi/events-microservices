"""Verify every provisioned Grafana query and the live OpenAPI contracts."""
import base64
import datetime
import json
import urllib.parse
import verify as api

report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"checks":[]}


def check(name,valid,details=None):
    report["checks"].append({"name":name,"passed":bool(valid),"details":details})
    print(("PASS " if valid else "FAIL ")+name,flush=True)
    if not valid:
        raise AssertionError(name)


def main():
    for port,expected in [(18081,["/participants","/participants/{id}"]),
                          (18083,["/commands/roles/{id}","/queries/roles/{id}","/queries/roles/{id}/history","/catalogue/roles"]),
                          (18084,["/events","/events/{id}/registrations"]),
                          (18085,["/logistics/resources","/logistics/reservations"]),
                          (18086,["/feedback","/feedback/{id}"]),
                          (18087,["/statistics/live","/statistics/snapshots"])]:
        status,spec=api.request(f"http://127.0.0.1:{port}/v3/api-docs",auth=False)
        check("Live OpenAPI document "+str(port),status==200 and all(path in spec.get("paths",{}) for path in expected),expected)
        status,_=api.request(f"http://127.0.0.1:{port}/swagger-ui/index.html",auth=False)
        check("Live Swagger UI "+str(port),status==200)
    auth="Basic "+base64.b64encode(("etudiant:"+api.ENV["GRAFANA_PASSWORD"]).encode()).decode()
    dashboard=json.loads((api.ROOT/"monitoring/grafana/dashboards/events.json").read_text(encoding="utf-8"))
    for panel in dashboard["panels"]:
        query=panel["targets"][0]["expr"]
        path="http://127.0.0.1:13001/api/datasources/proxy/uid/events-prometheus/api/v1/query?"+urllib.parse.urlencode({"query":query})
        status,result=api.request(path,auth=auth)
        values=result.get("data",{}).get("result",[]) if result else []
        check("Grafana panel has actual data: "+panel["title"],status==200 and bool(values),{"expression":query,"series":len(values)})
    status,info=api.request("http://127.0.0.1:18083/actuator/info",auth=False)
    policy=info.get("participantsPolicy",{}) if info else {}
    check("Effective resilience policy matches assignment",status==200 and policy.get("retryAttempts")==3
          and policy.get("rateLimitPerSecond")==5 and policy.get("loadBalancerRetryEnabled") is False
          and policy.get("retryingLoadBalancerInterceptors")==0,policy)
    report["status"]="PASSED"


if __name__=="__main__":
    try:
        main()
    except Exception as error:
        report["status"]="FAILED";report["error"]=type(error).__name__+": "+str(error)
        raise
    finally:
        destination=api.ROOT/".local/observability.json"
        destination.parent.mkdir(exist_ok=True)
        destination.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
