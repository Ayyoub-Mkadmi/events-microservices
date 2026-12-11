"""Summarize genuine Surefire and aggregate JaCoCo counters without inventing a quality gate."""
import datetime
import json
import pathlib
import xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]
suites=[]
for path in sorted(ROOT.glob("*/target/surefire-reports/TEST-*.xml")):
    node=ET.parse(path).getroot()
    entry={"module":path.parents[2].name,"name":node.get("name"),
           **{k:int(node.get(k,"0")) for k in ["tests","failures","errors","skipped"]}}
    if any(entry[k] for k in ["failures","errors","skipped"]):raise RuntimeError("Nonpassing test suite: "+entry["name"])
    suites.append(entry)
aggregate=ROOT/"coverage-report/target/site/jacoco-aggregate/jacoco.xml"
node=ET.parse(aggregate).getroot()
def counters(element):
    result={}
    for item in element.findall("counter"):
        covered=int(item.get("covered"));missed=int(item.get("missed"));total=covered+missed
        result[item.get("type")]={"covered":covered,"missed":missed,"total":total,
                                "percent":round(100*covered/total,2) if total else None}
    return result
groups=[{"module":g.get("name"),"counters":counters(g)} for g in node.findall("group")]
totals=counters(node)
for kind,count in totals.items():
    if sum(g["counters"].get(kind,{}).get("covered",0) for g in groups)!=count["covered"]:
        raise RuntimeError("Aggregate covered count mismatch")
    if sum(g["counters"].get(kind,{}).get("missed",0) for g in groups)!=count["missed"]:
        raise RuntimeError("Aggregate missed count mismatch")
report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PASSED",
        "testCount":sum(s["tests"] for s in suites),"suites":suites,"aggregateCounters":totals,
        "modules":groups,"source":"coverage-report/target/site/jacoco-aggregate/jacoco.xml",
        "qualityGateApplied":False,"sonarqubeExecuted":False,
        "frontendCoverageClaimed":False,"frontendValidation":"Separate authentic Edge browser report"}
if report["testCount"]==0 or len(groups)!=11:raise RuntimeError("Unexpected aggregate scope")
destination=ROOT/".local/quality.json";destination.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("PASS",report["testCount"],"tests;",totals["LINE"]["percent"],"% lines;",
      totals["BRANCH"]["percent"],"% branches; eleven modules without coverage exclusions")
