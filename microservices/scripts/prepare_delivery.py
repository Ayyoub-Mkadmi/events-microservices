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
    reports = {name: read_passed(name) for name in ["acceptance.json", "failure-scenarios.json", "platform-acceptance.json", "browser-verification.json", "quality.json", "demo-data.json", "postman-run.json", "observability.json"]}
    sonar = (read_passed("sonar-analysis.json") if (MICRO / ".local/sonar-analysis.json").exists()
             else json.loads((ROOT / "docs/evidence/sonar/release.json").read_text(encoding="utf-8")))
    if sonar["qualityGate"]["status"] != "OK" or sonar["openIssues"] or sonar["computeTask"]["warningCount"]:
        raise RuntimeError("Sonar release acceptance incomplete")
    source_digest = hashlib.sha256()
    for path in sorted(list(MICRO.glob("*/src/main/java/**/*.java")) + list(MICRO.glob("*/src/test/java/**/*.java"))):
        source_digest.update(path.relative_to(MICRO).as_posix().encode() + b"\0" + path.read_bytes())
    if source_digest.hexdigest() != sonar["provenance"]["analysisJavaSourcesSha256"]:
        raise RuntimeError("Java sources changed after Sonar release analysis")
    reports["sonar-analysis.json"] = sonar
    tests = []
    for path in sorted(MICRO.glob("*/target/surefire-reports/TEST-*.xml")):
        suite = ET.parse(path).getroot()
        entry = {"name": suite.get("name"), **{key: int(suite.get(key, "0")) for key in ["tests", "failures", "errors", "skipped"]}}
        if any(entry[key] for key in ["failures", "errors", "skipped"]):
            raise RuntimeError("Nonpassing test report: " + entry["name"])
        tests.append(entry)
    count = sum(suite["tests"] for suite in tests)
    services = {"config-server": "config-server", "discovery-server": "discovery-server", "gateway": "gateway",
                "participant-1": "participant-service", "participant-2": "participant-service", "role-service": "role-service",
                "event-service":"event-service","logistics-service":"logistics-service",
                "feedback-service":"feedback-service","statistics-service":"statistics-service"}
    command = ["docker", "compose", "-f", str(MICRO / "compose.yml")]
    ids = subprocess.check_output(command + ["ps", "-q"], text=True).splitlines()
    if len(ids) != 20:
        raise RuntimeError("Expected twenty running containers in this project")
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
    platform = reports["platform-acceptance.json"]
    browser = reports["browser-verification.json"]
    quality = reports["quality.json"]
    text("Agora : une application événementielle complète", "DS Architecture des composants — Spring Cloud, résilience, surveillance et CQRS.\n\nSix domaines métier, dix instances applicatives et six bases autonomes.\n\nÉvénements, inscriptions, rôles, matériel, réservations, avis et relevés statistiques dans une interface française.")
    text("Une extension maîtrisée du code initial", "Fork personnel : Ayyoub-Mkadmi/events-microservices.\nBase exacte : de7dfda, le commit initial.\n\nLe code initial src/ et pom.xml est conservé. La nouvelle application réside dans microservices/. Tache reste l'enum existant.\n\nLe périmètre a été élargi à la demande de l'utilisateur, sans importer le code de référence.")
    text("Une architecture aux frontières explicites", "Six bases indépendantes ; Participant x2 ; journal de rôles dans Axon Server.", "platform")
    evidence("Un tableau de bord alimenté par les services", "platform-dashboard", "Les mesures proviennent des services propriétaires.\n\nÉvénements, personnes, inscriptions, ressources, coûts et avis sont agrégés par REST.\n\nLes relevés enregistrés portent un horodatage distinct des mesures en direct.")
    evidence("Événements et inscriptions", "platform-events-registrations", "Dates cohérentes et capacité positive.\n\nSeules les identités présentes dans le répertoire peuvent être inscrites.\n\nDoublons et dépassements de capacité sont refusés ; l'annulation conserve les données.")
    text("La concurrence est une règle métier", "Un verrou PESSIMISTIC_WRITE protège l'événement avant comptage et inscription.\nUn verrou ressource protège le stock avant réservation.\n\nTests concurrents sur H2 puis sur MySQL réel pour les inscriptions : une place et deux candidats donnent 201 / 409.\n\nLes contraintes SQL et versions JPA complètent les contrôles.")
    evidence("Un répertoire utilisable sans copier d'UUID", "platform-participants-history", "Recherche par nom/prénom, pagination bornée et sélection d'une personne.\n\nDeux instances Participant partagent leur propre base.\n\nLes rôles restent distincts de l'identité et des inscriptions.")
    text("CQRS : intention, fait et projection", "RegisterRole / AssignRole / ClearRole sont les commandes.\nRoleRegistered / RoleAssigned / RoleCleared sont les événements persistés.\n\nLe tracking processor projette dans MySQL. QueryGateway et @QueryHandler lisent la projection.\n\nUn 202 n'implique pas une projection immédiatement actualisée.")
    text("Focus : le chemin d'un rôle", "Ce schéma zoome sur Participant/Rôle ; les autres domaines restent autonomes.", "diagram")
    evidence("Lire le vrai journal Axon", "platform-participants-history", "L'historique expose séquence, type, rôle et horodatage réel.\n\nLa lecture est bornée, avec curseur de continuation.\n\nAffecter le même rôle ne crée pas d'événement supplémentaire.")
    evidence("Matériel, disponibilité et réservations", "platform-logistics-reservations", "Catalogue, prix, stock et disponibilité.\n\nUne réservation concerne un événement existant, non annulé.\n\nLibérer une réservation rend le stock disponible en conservant la trace métier.")
    text("Des montants et une histoire cohérents", "BigDecimal remplace les calculs monétaires flottants.\nLe prix unitaire est copié lors de la réservation.\n\nModifier le catalogue ne réécrit pas un ancien total.\nUn stock inférieur aux réservations actives est refusé.\n\nL'archivage d'un matériel encore réservé est interdit.")
    evidence("Des avis liés à une participation réelle", "platform-feedback", "Une inscription est vérifiée par REST.\n\nNotes de 1 à 5, commentaire borné et unicité événement/participant.\n\nUn avis existant peut être modifié ou retiré ; un doublon est refusé.")
    text("Des statistiques réellement indépendantes", "Le service collecte les résumés Événements, Participant, Logistique et Avis.\n\nUne source indisponible produit une erreur explicite ; aucun relevé partiel n'est persisté.\n\nLes relevés antérieurs restent lisibles pendant la panne d'une source et après recréation du service Statistiques.")
    text("Une Gateway commune et sécurisée", "Les requêtes du navigateur et de Postman passent par /api.\nToutes les API métier refusent les appels anonymes.\n\nBasic Auth local ; les secrets restent dans .env ignoré.\nLes identifiants ne sont pas enregistrés dans le navigateur.\n\nLes ports directs sont réservés au diagnostic local.")
    text("Une résilience mesurée, pas seulement annotée", "Trois tentatives au total et deux pauses de 500 ms ; transport JDK sans retry implicite.\n\nLe rôle limite à cinq requêtes/s, avec circuit breaker et fallback 503 explicite.\nLes nouveaux clients ont un circuit par service distant et réessaient uniquement les GET.\n\nLes écritures ne sont pas réessayées automatiquement.")
    evidence("Découverte et équilibrage de charge", "eureka-instances", "Eureka découvre les services ; les routes utilisent lb://.\n\nLes deux identifiants d'instance Participant sont observés par les appels réels.\n\nLa reprise tient compte des caches de découverte.")
    text("Six bases : isoler les responsabilités et les pannes", "participants · roles · event · logistics · feedback · statistics\n\nSix conteneurs, comptes et volumes distincts.\nSHOW DATABASES vérifie que chaque compte ne voit que sa base métier.\n\nAucune jointure SQL interservice. Une base d'avis arrêtée n'empêche pas de lire un ancien relevé statistique.")
    evidence("Une traçabilité distribuée", "zipkin-distributed-trace", "Le contexte traverse les appels REST.\n\nUne trace Rôle/Participant est conservée en capture.\n\nLe scénario élargi vérifie aussi une trace reliant Statistiques et ses quatre producteurs.")
    evidence("Dix applications effectivement collectées", "prometheus-targets", "Les dix cibles applicatives sont UP après restauration.\n\nLa vérification interroge Prometheus et Grafana, pas seulement l'état des conteneurs.\n\nLes compteurs HTTP prouvent le nombre réel de tentatives.")
    evidence("Grafana : regarder les données produites", "grafana-dashboard", "Disponibilité, trafic, erreurs, circuit, retry et mémoire.\n\nLes six panneaux provisionnés retournent des séries réelles.\n\nLes mesures persistent dans le volume Prometheus.")
    text("Les cinq familles de panne ont été exercées", "Disponibilité : instances Participant arrêtées.\nLatence : six secondes dépassent le timeout de cinq secondes.\nDonnées incorrectes : réponse corrompue rejetée.\nRéseau : mauvaise URL puis restauration.\nDépendance externe : arrêts MySQL réels puis reprise.\n\nTous les services sont restaurés ; aucun volume supprimé.")
    text("Deux preuves de persistance complémentaires", "Axon : journal conservé après redémarrage ; une commande suivante reconstitue l'aggregate et actualise la projection.\n\nStatistiques : un relevé reste identique après recréation du conteneur applicatif.\n\nLes scénarios comparent les valeurs réelles et conservent leurs résultats JSON.")
    evidence("Des API documentées et vérifiées", "swagger-roles", "Swagger couvre les six services métier.\n\nLa collection Postman réalise le parcours complet et nettoie uniquement ses propres données.\n\nLes contrats sont décrits dans docs/API.md et PLATFORM.md.")
    text("Des vérifications complémentaires", f"{count} tests Maven/Spring réussis.\n{len(core['checks'])} contrôles initiaux ; {len(failures['checks'])} contrôles de panne/persistance.\n{len(platform['checks'])} contrôles de plateforme ; {len(browser['checks'])} contrôles Edge.\n\nPostman : {len(postman['requests'])} requêtes et {len(postman['assertions'])} assertions réussies.\nObservabilité : {len(reports['observability.json']['checks'])} contrôles.")
    evidence("Une couverture agrégée sans exclusions", "jacoco-platform", f"JaCoCo : {quality['aggregateCounters']['LINE']['percent']} % des lignes et {quality['aggregateCounters']['BRANCH']['percent']} % des branches.\n\nOnze modules, DTO et bootstrap inclus.\n\nLe navigateur est vérifié séparément. Le gate Sonar strict et ses mesures sont présentés ensuite.")
    text("Défendre les choix et leurs limites", "Pourquoi un verrou ? Pour protéger une capacité ou un stock sous concurrence.\nPourquoi copier le prix ? Pour conserver le coût historique.\nPourquoi une projection ? Pour séparer commandes et lectures.\nPourquoi un relevé local ? Pour relire sans toutes les sources.\n\nREST ne fournit pas une transaction distribuée. Une annulation concurrente peut demander une réconciliation.")
    jira = json.loads((ROOT / "docs/evidence/jira.json").read_text(encoding="utf-8"))
    text("Git et Jira : une livraison traçable", f"Commits structurés depuis le commit initial, sans réécriture.\n\nProjet KAN : deux epics, KAN-1 et KAN-12.\n{len(jira['issues'])} tâches liées aux commits et aux preuves réelles.\n\nLes statuts reflètent les validations ; l'activité n'est pas antidatée.\nLa maîtrise orale reste à démontrer par l'étudiant.")

    evidence("SonarQube : une analyse réelle de tout le Java", "sonar-release", "Quality gate Agora Excellence : Passed.\n\nZéro bug, vulnérabilité, code smell ou hotspot ouvert ; aucune alerte d'analyse.\n\nCouverture combinée Sonar : 80,3 % ; lignes : 85,0 % ; branches : 67,5 %.\nCes métriques diffèrent du pourcentage de lignes JaCoCo.")
    text("Corriger puis mesurer à nouveau", "18 constats initiaux corrigés, puis un dernier chemin URI rendu configurable après un gate strict en échec.\n\nRésultat final : zéro constat ouvert, aucune règle désactivée, aucun constat accepté ou masqué, aucune exclusion ajoutée.\n\nAnalyse liée au commit 2ab46e8 et aux empreintes des sources et du rapport JaCoCo. Le gate Sonar par défaut reste intact.")
    evidence("Jira : des tickets reliés au code livré", "jira-linked-done", "Capture authentique de KAN-18 dans Opera : statut Done, epic parent et lien GitHub natif.\n\nLes identifiants et les dates proviennent du projet réel KAN.\n\nLes preuves de clôture finale sont conservées dans docs/evidence/jira.json.")
    board = ROOT / "docs/evidence/screenshots/jira-final-board.png"
    if board.exists():
        evidence("Jira : vérification de la clôture", "jira-final-board", "Vue réelle du projet KAN après validation et publication.\n\nVingt éléments : deux epics et dix-huit tâches, tous Done.\n\nLa lecture API paginée et les liens GitHub complètent la capture visible.")
    text("Rejouer la démonstration sur cette machine", "Mode application : vingt conteneurs, interface sur localhost:18080.\n\nMode qualité séparé : SonarQube et PostgreSQL dédiés sur localhost:19000 ; les services applicatifs sont temporairement arrêtés puis restaurés sans effacer leurs volumes.\n\nCette séparation respecte les 7,38 Gio disponibles dans Docker. Sonar Community analyse le Java ; les parcours frontend sont vérifiés dans Edge.")
    destination = ROOT / "docs/presentation/slides.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(slides, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Verified delivery evidence and", len(slides), "French slides prepared.")


if __name__ == "__main__":
    main()
