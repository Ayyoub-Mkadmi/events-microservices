"""Idempotent university demonstration data; preserves existing records and credentials."""
import datetime
import json
import time
import urllib.parse
import verify as api
report={"timestamp":datetime.datetime.now(datetime.timezone.utc).isoformat(),"created":{},"reused":{},"fixtures":{}}
def request(path,method="GET",body=None,expected=(200,201)):
    status,data=api.request("/api"+path,method,body)
    if status not in expected:raise RuntimeError("Demo request rejected with HTTP "+str(status)+" at "+path.split("?")[0])
    return data
def all_pages(path):
    result=[];page=0
    while True:
        data=request(path+("&" if "?" in path else "?")+"page="+str(page)+"&size=50")
        result.extend(data["content"]);page+=1
        if page>=data["totalPages"]:return result
def mark(kind,created):
    target=report["created"] if created else report["reused"];target[kind]=target.get(kind,0)+1
def main():
    people=[]
    for name,role in [("Amal","ORGANISATEUR"),("Nour","ANIMATEUR"),("Aziz","SERVEUR"),("Inès","INVITE"),("Youssef","INVITE"),("Sarra","INVITE")]:
        existing=all_pages("/participants?"+urllib.parse.urlencode({"q":"DémoAgora"}))
        row=next((p for p in existing if p["nom"]=="DémoAgora" and p["prenom"]==name),None)
        created=row is None
        if created:row=request("/participants","POST",{"nom":"DémoAgora","prenom":name})
        mark("participants",created);people.append(row)
        status,_=api.request("/api/queries/roles/"+row["id"])
        if status==404:
            request("/commands/roles/"+row["id"],"POST",expected=(202,));time.sleep(.35)
            request("/commands/roles/"+row["id"],"PUT",{"tache":role},expected=(202,));time.sleep(.35)
    events=[]
    for title,day,capacity in [("Forum des projets","2027-01-16",60),("Atelier architecture","2027-01-18",30),("Rencontre alumni","2027-01-20",80)]:
        title="Démo Agora · "+title
        row=next((e for e in all_pages("/events") if e["title"]==title),None)
        created=row is None
        if created:row=request("/events","POST",{"title":title,"startsOn":day,"endsOn":day,"capacity":capacity})
        mark("events",created);events.append(row)
    for ei,pi in [(0,0),(0,1),(0,2),(0,3),(1,0),(1,4),(1,5),(2,1),(2,2)]:
        e,p=events[ei],people[pi]
        if e["cancelled"]:continue
        existing=request("/events/"+e["id"]+"/registrations")
        created=not any(r["participantId"]==p["id"] for r in existing)
        if created:request("/events/"+e["id"]+"/registrations","POST",{"participantId":p["id"]})
        mark("registrations",created)
    resources=[]
    for description,price,stock in [("Chaises",2.50,100),("Vidéoprojecteur",75,4),("Pause-café",6,200),("Kit sonorisation",110,2)]:
        description="Démo Agora · "+description
        row=next((r for r in all_pages("/logistics/resources") if r["description"]==description),None)
        created=row is None
        if created:row=request("/logistics/resources","POST",{"description":description,"unitPrice":price,"stock":stock})
        mark("resources",created);resources.append(row)
    for ei,ri,quantity in [(0,0,20),(0,1,1),(0,2,40),(1,0,15),(1,1,1),(2,3,1)]:
        e,r=events[ei],resources[ri]
        if e["cancelled"] or not r["active"]:continue
        existing=all_pages("/logistics/reservations?eventId="+e["id"])
        created=not any(x["resourceId"]==r["id"] and not x["cancelled"] for x in existing)
        if created:request("/logistics/reservations","POST",{"eventId":e["id"],"resourceId":r["id"],"quantity":quantity})
        mark("reservations",created)
    for ei,pi,rating,comment in [(0,0,5,"Échanges enrichissants et organisation fluide."),(0,1,4,"Très bonne découverte des projets."),(1,4,5,"Atelier concret, matériel disponible."),(2,2,5,"Une rencontre utile et bien préparée.")]:
        e,p=events[ei],people[pi]
        if e["cancelled"]:continue
        existing=all_pages("/feedback?eventId="+e["id"])
        created=not any(x["participantId"]==p["id"] for x in existing)
        if created:request("/feedback","POST",{"eventId":e["id"],"participantId":p["id"],"rating":rating,"comment":comment})
        mark("feedback",created)
    snapshot=request("/statistics/snapshots","POST")
    report["fixtures"]={"participants":[p["id"] for p in people],"events":[e["id"] for e in events],
                        "resources":[r["id"] for r in resources],"snapshot":snapshot["id"]}
    report["status"]="PASSED"
    print("PASS genuine university demo data created/reused:",report["created"],report["reused"],flush=True)

if __name__=="__main__":
    try:main()
    except Exception as error:
        report["status"]="FAILED";report["error"]=type(error).__name__+": "+str(error)
        raise
    finally:
        (api.ROOT/".local/demo-data.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

