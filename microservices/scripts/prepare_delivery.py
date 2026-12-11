"""Publish only successful local validation reports and build a factual French deck source."""
import datetime
import hashlib
import json
import pathlib
import subprocess
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
MICRO = ROOT / "microservices"
EVIDENCE = ROOT / "docs/evidence/runtime"


def read_passed(name):
    source = MICRO / ".local" / name
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("status") != "PASSED":
        raise RuntimeError("Validation not passed: " + name)
    return data


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    reports = {name: read_passed(name) for name in ["acceptance.json", "failure-scenarios.json", "postman-run.json", "observability.json"]}
    tests = []
    for path in sorted(MICRO.glob("*/target/surefire-reports/TEST-*.xml")):
        suite = ET.parse(path).getroot()
        entry = {"name": suite.get("name"), **{key: int(suite.get(key, "0")) for key in ["tests", "failures", "errors", "skipped"]}}
        if any(entry[key] for key in ["failures", "errors", "skipped"]):
            raise RuntimeError("Nonpassing test report: " + entry["name"])
        tests.append(entry)
    count = sum(suite["tests"] for suite in tests)
    services = {"config-server": "config-server", "discovery-server": "discovery-server", "gateway": "gateway",
                "participant-1": "participant-service", "participant-2": "participant-service", "role-service": "role-service"}
    command = ["docker", "compose", "-f", str(MICRO / "compose.yml")]
    ids = subprocess.check_output(command + ["ps", "-q"], text=True).splitlines()
    if len(ids) != 12:
        raise RuntimeError("Expected twelve running containers in this project")
    containers = []
    for cid in ids:
        raw = json.loads(subprocess.check_output(["docker", "inspect", cid], text=True))[0]
        labels = raw["Config"]["Labels"]
        if labels.get("com.docker.compose.project") != "events-microservices":
            raise RuntimeError("Unexpected project")
        service = labels["com.docker.compose.service"]
        bindings = [binding for values in raw["NetworkSettings"]["Ports"].values() if values for binding in values]
        if any(binding["HostIp"] != "127.0.0.1" for binding in bindings):
            raise RuntimeError("Unexpected external port binding")
        entry = {"service": service, "containerId": cid, "imageId": raw["Image"], "running": raw["State"]["Running"],
                 "health": raw["State"].get("Health", {}).get("Status"), "publishedPorts": bindings,
                 "volumes": [{key: mount.get(key) for key in ["Name", "Destination"]}
                             for mount in raw["Mounts"] if mount["Type"] == "volume"]}
        if not entry["running"] or entry["health"] not in [None, "healthy"]:
            raise RuntimeError("Unhealthy container: " + service)
        if service in services:
            module = services[service]
            artifact = MICRO / module / "target" / (module + "-1.0.0-SNAPSHOT.jar")
            expected = hashlib.sha256(artifact.read_bytes()).hexdigest()
            actual = subprocess.check_output(["docker", "exec", cid, "sha256sum", "/app/application.jar"], text=True).split()[0]
            uid = subprocess.check_output(["docker", "exec", cid, "id", "-u"], text=True).strip()
            if actual != expected or uid != "10001":
                raise RuntimeError("Runtime artifact/user mismatch: " + service)
            entry.update({"jarSha256": actual, "matchesBuiltJar": True, "uid": uid})
        containers.append(entry)
    runtime = {"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(), "status": "PASSED",
               "validatedSourceCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
               "testCount": count, "testSuites": tests, "containers": containers,
               "initialSourceUnchanged": subprocess.check_output(["git", "diff", "de7dfda", "--", "src", "pom.xml"], cwd=ROOT, text=True) == ""}
    if not runtime["initialSourceUnchanged"]:
        raise RuntimeError("Unexpected changes to initial application")
    for name, report in reports.items():
        (EVIDENCE / name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (EVIDENCE / "runtime-verification.json").write_text(json.dumps(runtime, ensure_ascii=False, indent=2), encoding="utf-8")
    image_proofs = [json.loads(path.read_text(encoding="utf-8"))
                    for path in (MICRO / ".local/image-cache").glob("*/*/verification.json")]
    (EVIDENCE / "image-verification.json").write_text(json.dumps({"images": image_proofs}, indent=2), encoding="utf-8")

    screenshots = ROOT / "docs/evidence/screenshots"
    if not (screenshots / "index.json").exists():
        raise RuntimeError("Capture genuine screenshots before preparing the deck")
    for shot in json.loads((screenshots / "index.json").read_text(encoding="utf-8")):
        if hashlib.sha256((screenshots / (shot["page"] + ".png")).read_bytes()).hexdigest() != shot.get("sha256"):
            raise RuntimeError("Screenshot provenance mismatch: " + shot["page"])
    core = reports["acceptance.json"]
    failures = reports["failure-scenarios.json"]
    postman = reports["postman-run.json"]
    slides = []
    def text(title, body, kind=None):
        slides.append({"title": title, "description": body, **({"type": kind} if kind else {})})
    def evidence(title, image, body):
        path = "docs/evidence/screenshots/" + image + ".png"
        if not (ROOT / path).exists():
            raise RuntimeError("Missing screenshot: " + path)
        slides.append({"title": title, "image": path, "description": body})
    text("Des rôles fiables pour les participants", "DS Architecture des composants — Spring Cloud, résilience et CQRS.\n\nModule : affecter, remplacer et retirer un rôle existant.\n\nProjet issu du commit initial de eventsProject. Validation réelle sous Docker, sans service cloud requis.")
    text("Un fork propre, une contribution délimitée", "Fork : Ayyoub-Mkadmi/events-microservices.\nBase exacte : de7dfda, le commit initial.\n\nLe code initial src/ et pom.xml est conservé. Le reactor microservices porte la nouvelle architecture. Tache reste l'enum INVITE, ORGANISATEUR, SERVEUR, ANIMATEUR.\n\nAucune migration de données historique n'est prétendue.")
    text("Des services autonomes et découvrables", "Config Server centralise les paramètres ; Eureka fournit les instances. La Gateway expose aussi directement le répertoire.", "diagram")
    text("CQRS : l'intention, le fait, la lecture", "RegisterRole / AssignRole / ClearRole sont des commandes.\nRoleRegistered / RoleAssigned / RoleCleared sont des faits persistés dans Axon Server.\n\nLe tracking processor projette les faits dans MySQL. QueryGateway et @QueryHandler lisent cette projection.\n\nHTTP 202 ne garantit pas une projection immédiatement actualisée : le client relit avec une attente bornée.")
    text("Une politique de résilience mesurée", "RateLimiter(CircuitBreaker(Retry(appel REST))).\n\nTrois tentatives au total, deux pauses de 500 ms. Le retry interne LoadBalancer est désactivé pour éviter six tentatives.\n\nCinq requêtes par seconde et par instance Rôle. Circuit ouvert après échecs persistants, puis sondes de récupération. Timeout de lecture : cinq secondes par tentative.")
    text("Des erreurs explicites, aucune donnée inventée", "404 : participant ou profil absent. 409 : profil déjà enregistré. Les codes métier traversent la sérialisation Axon.\n\n429 : limite atteinte. 503 : dépendance indisponible. Le fallback signale degraded=true avec participant=null.\n\n504 : résultat de commande non confirmé ; une écriture peut encore aboutir. Relire avant de réessayer.")
    evidence("Une interface française reliée aux vraies API", "interface-cqrs", "L'interface crée un participant et pilote les commandes. La lecture affichée provient de QueryGateway et de MySQL.\n\nLe mot de passe local n'est pas conservé ni montré dans cette capture.")
    evidence("Eureka : deux instances du répertoire", "eureka-instances", "Les instances Participant sont enregistrées séparément. La Gateway et le service Rôle utilisent Spring Cloud LoadBalancer.\n\nLes appels réels ont atteint les deux instances.")
    evidence("Axon Server : commandes et journal persistant", "axon-server", "Le service Rôle se connecte par gRPC. Les événements persistent dans un volume dédié.\n\nL'aggregate reconstruit son état à partir des faits. Une affectation identique ne produit pas de nouvel événement.")
    text("Deux bases, deux responsabilités", "MySQL participants appartient au répertoire. MySQL roles contient la projection et les tokens du service Rôle.\n\nLes comptes métier ont été interrogés : chacun voit sa propre base et pas celle de l'autre service.\n\nPendant une panne réelle de la base Participant, la projection Rôle reste lisible et les commandes dépendantes sont bloquées.")
    evidence("Zipkin : une trace à travers les services", "zipkin-distributed-trace", "Une même trace contient des spans du service Rôle et du répertoire Participant.\n\nMicrometer propage le contexte sur l'appel REST. Les logs incluent traceId et spanId.")
    evidence("Prometheus : six applications collectées", "prometheus-targets", "Les six targets applicatives sont UP. Le scénario vérifie la collecte, et pas seulement le démarrage du conteneur.\n\nLes compteurs HTTP ont permis de détecter puis corriger le double retry.")
    evidence("Grafana : visualiser les mesures collectées", "grafana-dashboard", "Datasource et dashboard sont provisionnés. Une requête réelle via Grafana retourne les mesures Prometheus.\n\nDisponibilité, débit, erreurs, retry, circuit et mémoire sont observables.")
    text("Les cinq types de panne ont été exercés", "Disponibilité : les deux instances arrêtées déclenchent le fallback.\nLatence : six secondes dépassent le timeout de cinq secondes.\nDonnées incorrectes : réponse corrompue refusée.\nRéseau : URL interservice inexistante, puis restauration.\nDépendance externe : arrêt réel de MySQL, écriture bloquée, puis récupération.\n\nTous les services sont restaurés après les tests.")
    text("Persistance et reprise démontrées", "Le profil et sa revision survivent à la recréation du service Rôle.\n\nUne nouvelle commande après recréation reconstitue l'aggregate depuis Axon. Le redémarrage d'Axon Server conserve le journal et permet une affectation suivante.\n\nLe participant de validation termine avec INVITE, revision 3.")
    evidence("Swagger : commandes et requêtes documentées", "swagger-roles", "Les contrats des commandes et des lectures sont exposés par OpenAPI.\n\nLa collection Postman utilise les mêmes routes, un UUID de scénario et les identifiants locaux en mémoire.")
    text("Postman et validation automatisée", f"Collection exécutée avec le Postman Runtime fourni par Postman Desktop {postman['desktopVersion']}.\n{len(postman['requests'])} requêtes et {len(postman['assertions'])} assertions, toutes réussies.\n\n{count} tests Maven réussis ; {len(core['checks'])} contrôles d'acceptation et {len(failures['checks'])} contrôles de panne/persistance.\n\nLes JAR des six conteneurs applicatifs sont identiques aux JAR construits ; UID 10001.")
    evidence("JaCoCo : des tests au-delà du chemin nominal", "jacoco-role-service", "Fixtures Axon, contrats MVC, projection JPA/H2, tracking processor et appels HTTP réels.\n\nUn test gRPC protège contre le conflit Guava détecté lors de la connexion réelle à Axon.")
    text("Défendre les choix et leurs limites", "Pourquoi deux bases ? Pour séparer la propriété des données.\nPourquoi une projection ? Pour découpler lecture et commande.\nPourquoi 202 ? Pour expliciter la cohérence éventuelle.\nPourquoi pas de retry sur une écriture distante ? Pour éviter les doublons.\n\nLaboratoire local : Basic Auth, aucun TLS ni haute disponibilité prétendus. Les sources et les limites sont documentées en français.")
    jira_path = ROOT / "docs/evidence/jira.json"
    if jira_path.exists():
        jira = json.loads(jira_path.read_text(encoding="utf-8"))
        text("Git et Jira : une traçabilité réelle", "Commits séparés par responsabilité, branche issue du commit initial.\n\nProjet Jira : " + jira["projectUrl"] + "\nTickets réels reliés aux commits et aux vérifications.\n\nLes statuts reflètent les résultats effectivement obtenus.")
    else:
        text("Git : une traçabilité réelle", "Commits séparés par responsabilité, branche issue du commit initial et preuves versionnées.\n\nL'installation Atlassian est confirmée et la création du projet autorisée. Les outils Jira restent absents de cette session : aucun projet ou ticket n'est inventé.\n\nLe backlog d'import et les liens de commits sont préparés.")
    destination = ROOT / "docs/presentation/slides.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(slides, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Verified delivery evidence and", len(slides), "French slides prepared.")


if __name__ == "__main__":
    main()
