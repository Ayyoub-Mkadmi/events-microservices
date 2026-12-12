"""Operate the isolated local SonarQube project; secrets protected with Windows DPAPI."""
import argparse
import base64
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import json
import os
import pathlib
import secrets
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[2]
MICRO=ROOT/"microservices"
LOCAL=MICRO/".local/quality"
LOCAL.mkdir(parents=True,exist_ok=True)
HOST="http://127.0.0.1:19000"
PROJECT="agora-microservices"
EXPECTED_MANIFEST="sha256:3716d75ab09e213b7147a5cf672e6a47e754aa9d10bcd4f30c6a6af24c1687ac"
CREDS=LOCAL/"credentials.dpapi"
class Blob(ctypes.Structure):
    _fields_=[("length",wintypes.DWORD),("data",ctypes.POINTER(ctypes.c_byte))]
def protect(data,decrypt=False):
    buffer=ctypes.create_string_buffer(data)
    source=Blob(len(data),ctypes.cast(buffer,ctypes.POINTER(ctypes.c_byte)));target=Blob()
    fn=ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    if not fn(ctypes.byref(source),None,None,None,None,1,ctypes.byref(target)):
        raise RuntimeError("Windows DPAPI operation failed")
    try:return ctypes.string_at(target.data,target.length)
    finally:ctypes.windll.kernel32.LocalFree(target.data)
def credentials():
    if not CREDS.exists():raise RuntimeError("Initialize isolated Sonar credentials first")
    return json.loads(protect(CREDS.read_bytes(),True))
def save_credentials(data):
    CREDS.write_bytes(protect(json.dumps(data).encode()))
def api(path,method="GET",payload=None,secret=None,allow_error=False):
    auth=secret if secret is not None else credentials()["password"]
    req=urllib.request.Request(HOST+path,method=method,
        data=urllib.parse.urlencode(payload).encode() if payload is not None else None,
        headers={"Authorization":"Basic "+base64.b64encode(("admin:"+auth).encode()).decode(),
                 "Content-Type":"application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req,timeout=30) as response:
            raw=response.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        if allow_error:
            response=json.loads(error.read())
            return {"httpError":error.code,"errors":response.get("errors",[])}
        raise RuntimeError("Sonar API returned HTTP "+str(error.code)+" for "+path.split("?")[0]) from None
def compose(*args,application=False):
    path=MICRO/("compose.yml" if application else "quality/compose.yml")
    result=subprocess.run(["docker","compose","-f",str(path),*args],capture_output=True,text=True,timeout=360)
    if result.returncode:raise RuntimeError("Owned Compose operation failed: "+args[0])
    return result.stdout
def start(all_application=False):
    proof_path=MICRO/".local/image-cache/library_sonarqube/community/verification.json"
    proof=json.loads(proof_path.read_text())
    if proof["manifestDigest"]!=EXPECTED_MANIFEST or not proof["loaded"]:
        raise RuntimeError("Sonar image does not match the reviewed manifest")
    image=json.loads(subprocess.check_output(["docker","image","inspect","sonarqube:community"],text=True))[0]
    if image["Id"]!=proof["loadedImageId"]:raise RuntimeError("Loaded Sonar image changed")
    p=MICRO/"quality/.env"
    if not p.exists():p.write_text("SONAR_DB_PASSWORD="+secrets.token_urlsafe(32)+"\n",encoding="utf-8")
    lines=p.read_text().splitlines()
    lines=[line for line in lines if not line.startswith("SONAR_IMAGE=")]
    lines.append("SONAR_IMAGE="+image["Id"]);p.write_text("\n".join(lines)+"\n",encoding="utf-8")
    # Bounded memory during scanning; preserve intentional stops and every volume.
    wanted={"zipkin","prometheus","grafana","statistics-service"}
    rows=[json.loads(line) for line in compose("ps","--format","json",application=True).splitlines() if line.strip()]
    paused=[r["Service"] for r in rows if (all_application or r["Service"] in wanted) and r["State"]=="running"]
    state={"pausedServices":paused,"reason":"Temporary scan memory budget","restored":False}
    (LOCAL/"application-pause.json").write_text(json.dumps(state,indent=2))
    if paused:compose("stop",*paused,application=True)
    compose("up","-d","--pull","never")
    for _ in range(90):
        try:
            with urllib.request.urlopen(HOST+"/api/system/status",timeout=3) as response:
                status=json.load(response)
                if status.get("status")=="UP":
                    (LOCAL/"server-status.json").write_text(json.dumps(status,indent=2))
                    print("SonarQube is UP:",status.get("version"),flush=True)
                    return
        except (OSError,urllib.error.URLError):pass
        time.sleep(2)
    raise RuntimeError("SonarQube did not become ready")
def initialize():
    if CREDS.exists():
        if api("/api/authentication/validate").get("valid") is not True:
            raise RuntimeError("Stored operator credential rejected")
        print("Existing isolated credentials preserved",flush=True);return
    password=secrets.token_urlsafe(32)
    api("/api/users/change_password","POST",{"login":"admin","previousPassword":"admin","password":password},secret="admin")
    save_credentials({"password":password})
    created=api("/api/projects/create","POST",{"project":PROJECT,"name":"Agora Microservices","visibility":"private"})
    token=api("/api/user_tokens/generate","POST",{"name":"agora-quality-analysis","type":"PROJECT_ANALYSIS_TOKEN","projectKey":PROJECT})["token"]
    save_credentials({"password":password,"analysisToken":token})
    (LOCAL/"project.json").write_text(json.dumps({"key":created["project"]["key"],"name":created["project"]["name"]},indent=2))
    print("Private Sonar project created; password rotated and token protected with DPAPI",flush=True)
def configure_gate():
    name="Agora Excellence"
    gates=api("/api/qualitygates/list")["qualitygates"]
    if not any(g["name"]==name for g in gates):api("/api/qualitygates/create","POST",{"name":name})
    current=api("/api/qualitygates/show?"+urllib.parse.urlencode({"name":name}))
    desired=[("bugs","GT","0"),("vulnerabilities","GT","0"),("code_smells","GT","0"),
             ("security_hotspots_reviewed","LT","100"),("coverage","LT","80"),("duplicated_lines_density","GT","3")]
    for metric,op,error in desired:
        existing=next((c for c in current.get("conditions",[]) if c["metric"]==metric),None)
        if existing:
            if existing["op"]!=op or str(existing["error"])!=error:raise RuntimeError("Existing dedicated gate condition differs")
        else:api("/api/qualitygates/create_condition","POST",{"gateName":name,"metric":metric,"op":op,"error":error})
    api("/api/qualitygates/select","POST",{"gateName":name,"projectKey":PROJECT})
    policy={"name":name,"conditions":[{"metric":m,"op":o,"error":e} for m,o,e in desired],
            "defaultGateModified":False,"scope":"Overall code, not only new code"}
    (LOCAL/"gate-policy.json").write_text(json.dumps(policy,indent=2))
    print("Dedicated strict overall-code gate selected; default Sonar way unchanged",flush=True)
def scan(label):
    tool=MICRO/"scripts/Invoke-SonarAnalysis.ps1"
    if not tool.exists():raise RuntimeError("Prepared Maven runner missing")
    digest=hashlib.sha256()
    sources=sorted(list(MICRO.glob("*/src/main/java/**/*.java"))+list(MICRO.glob("*/src/test/java/**/*.java")))
    for path in sources:
        digest.update(path.relative_to(MICRO).as_posix().encode()+b"\0"+path.read_bytes())
    source={"sourceCommit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "analysisJavaSourcesSha256":digest.hexdigest(),"javaSourceFiles":len(sources)}
    env=dict(os.environ,SONAR_TOKEN=credentials()["analysisToken"],SONAR_HOST_URL=HOST,SONAR_USER_HOME=str(LOCAL/"scanner-home"))
    task=MICRO/"target/sonar/report-task.txt"
    task.unlink(missing_ok=True)
    with (LOCAL/(label+"-scanner.log")).open("w",encoding="utf-8") as log:
        result=subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",str(tool)],
            cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
    # PowerShell wrappers can retain native warning records; task result is independently verified.
    task=MICRO/"target/sonar/report-task.txt"
    if not task.exists():raise RuntimeError("Scanner did not produce a compute task; inspect local log")
    fields=dict(line.split("=",1) for line in task.read_text().splitlines() if "=" in line)
    fields.update(source)
    fields["coverageReportSha256"]=hashlib.sha256((MICRO/"coverage-report/target/site/jacoco-aggregate/jacoco.xml").read_bytes()).hexdigest()
    (LOCAL/(label+"-task.json")).write_text(json.dumps(fields,indent=2))
    print("Scanner submitted a real compute task",flush=True)
    collect(label,fields["ceTaskId"])
def collect(label,task_id=None):
    receipt=json.loads((LOCAL/(label+"-task.json")).read_text())
    if task_id is None:task_id=receipt["ceTaskId"]
    for _ in range(120):
        task=api("/api/ce/task?"+urllib.parse.urlencode({"id":task_id,"additionalFields":"warnings"}))["task"]
        if task["status"] in ["SUCCESS","FAILED","CANCELED"]:break
        time.sleep(2)
    if task["status"]!="SUCCESS":raise RuntimeError("Compute task did not succeed")
    gate=api("/api/qualitygates/project_status?"+urllib.parse.urlencode({"analysisId":task["analysisId"]}))
    metric_keys="bugs,vulnerabilities,code_smells,security_hotspots,coverage,line_coverage,branch_coverage,duplicated_lines_density,ncloc,reliability_rating,security_rating,sqale_rating"
    measures=api("/api/measures/component?"+urllib.parse.urlencode({"component":PROJECT,"metricKeys":metric_keys}))
    issues=[];page=1
    while True:
        batch=api("/api/issues/search?"+urllib.parse.urlencode({"componentKeys":PROJECT,"resolved":"false","p":page,"ps":100}))
        issues.extend([{k:i.get(k) for k in ["key","rule","severity","component","line","message","type","status"]} for i in batch["issues"]])
        if page*100>=batch["total"]:break
        page+=1
    hotspots=api("/api/hotspots/search?"+urllib.parse.urlencode({"project":PROJECT,"ps":100}))
    report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ANALYZED",
       "label":label,"projectKey":PROJECT,"projectUrl":HOST+"/dashboard?id="+PROJECT,
       "serverVersion":json.loads((LOCAL/"server-status.json").read_text()).get("version"),
       "computeTask":{k:task.get(k) for k in ["id","status","analysisId","submittedAt","executedAt","warningCount","warnings"]},
       "provenance":{k:receipt.get(k) for k in ["sourceCommit","analysisJavaSourcesSha256","javaSourceFiles","coverageReportSha256"]},
       "qualityGate":gate["projectStatus"],"measures":measures["component"]["measures"],
       "openIssues":issues,"securityHotspots":hotspots.get("hotspots",[]),
       "gatePolicy":json.loads((LOCAL/"gate-policy.json").read_text()) if (LOCAL/"gate-policy.json").exists() else {"name":"Sonar way","defaultGateModified":False},
       "sourceExclusionsAdded":False,"analysisScope":"Java application and test sources in the eleven Maven code modules; frontend validated separately in Edge"}
    if label=="release":
        metrics={m["metric"]:float(m["value"]) for m in report["measures"] if "value" in m}
        if (report["qualityGate"]["status"]!="OK" or issues or report["securityHotspots"]
            or task.get("warningCount",0) or metrics.get("coverage",0)<80):
            raise RuntimeError("Release quality acceptance is incomplete")
        report["status"]="PASSED"
    (LOCAL/(label+"-analysis.json")).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    if label == "release":
        # The delivery checker consumes this exact accepted analysis, never an older run.
        (MICRO/".local/sonar-analysis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Actual gate:",report["qualityGate"]["status"],"open findings:",len(issues),
          "hotspots:",len(report["securityHotspots"]),flush=True)
def restore(stop_quality=False):
    if stop_quality:compose("stop")
    p=LOCAL/"application-pause.json"
    if p.exists():
        state=json.loads(p.read_text());services=state["pausedServices"]
        if services:compose("up","-d","--no-build","--pull","never","--wait","--wait-timeout","300",*services,application=True)
        state["restored"]=True;p.write_text(json.dumps(state,indent=2))
    print("Owned application services restored; no volumes removed",flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=["start","initialize","gate","scan","collect","restore"])
    parser.add_argument("--label",default="baseline");parser.add_argument("--stop-quality",action="store_true")
    parser.add_argument("--pause-application",action="store_true",default=True,help="Run quality with the owned application paused to fit the Docker memory budget (default)")
    args=parser.parse_args()
    if args.action=="start":start(args.pause_application)
    elif args.action=="initialize":initialize()
    elif args.action=="gate":configure_gate()
    elif args.action=="scan":scan(args.label)
    elif args.action=="collect":collect(args.label)
    else:restore(args.stop_quality)

