> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

# eventsProject — DS Microservices

Architecture Spring Cloud et module **rôles Participant**, issus du commit initial
`de7dfdae59987cab76d18946bd8be8cd9cc3e1ff` de
[mhbxii/pipeline_devops_igl5](https://github.com/mhbxii/pipeline_devops_igl5).
Le code initial `src/` et son `pom.xml` restent inchangés ; le projet distribué
est dans [microservices/](microservices/).

**Validé le 11 décembre 2026 sur Docker réel** : 38 tests Maven/Spring, 42 contrôles
d'acceptation, 18 contrôles de panne/persistance, 12 requêtes et 12 assertions avec
le Postman Runtime installé, et 11 contrôles Swagger/Grafana/politique effective.
Les preuves sont dans [docs/evidence/runtime](docs/evidence/runtime/).

## Démarrer et démontrer

Prérequis : JDK 17+, Maven, Docker Desktop/Compose et Python 3 existants.
Le script Build.ps1 sélectionne les outils déjà installés sur ce poste ; il ne les installe pas.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Build.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Initialize-Environment.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Start.ps1
```

Compilation portable : `mvn -f microservices/pom.xml clean verify`.
Start.ps1 construit les images locales, télécharge si nécessaire les images publiques,
attend les healthchecks puis le routage réel via la Gateway.

Interface : **http://localhost:18080**. Utilisateur : `etudiant`.
Mot de passe : clé DEMO_PASSWORD dans `microservices/.env`, généré localement et
ignoré par Git. Ne pas publier ce fichier. Les ports sont liés à 127.0.0.1.

```powershell
python microservices/scripts/verify.py
python microservices/scripts/verify_failures.py
python microservices/scripts/run_postman.py
python microservices/scripts/verify_observability.py
```

La collection peut aussi être importée dans Postman Desktop :
[events-microservices.postman_collection.json](microservices/postman/events-microservices.postman_collection.json).
Le runner utilise le runtime de l'installation Postman existante, sans installer Newman.
Les pannes physiques sont réversibles et ciblent uniquement ce projet Compose.

Pour validation, captures et présentation complètes sur ce poste (Edge, Playwright
et PowerPoint existants) :
`powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Verify-All.ps1 -WithPresentation`.

## Architecture

Config Server centralise les paramètres ; Eureka découvre les services et leurs
instances ; Gateway authentifie et route. Participant possède sa base MySQL.
Rôle utilise Axon Server pour les commandes/événements et une autre base MySQL pour
la projection CQRS. Deux instances Participant sont réellement équilibrées.

`Tache` reste l'enum INVITE, ORGANISATEUR, SERVEUR, ANIMATEUR. Retry : trois tentatives,
500 ms de pause. Limiteur : cinq requêtes/seconde. Circuit breaker, fallback explicite,
timeout, traces Zipkin, métriques Prometheus et dashboard Grafana sont vérifiés.

| Accès local | URL |
| --- | --- |
| Interface / Gateway | http://localhost:18080 |
| Eureka | http://localhost:18761 |
| Axon Server | http://localhost:18024 |
| Swagger Participant / Rôles | http://localhost:18081/swagger-ui/index.html / http://localhost:18083/swagger-ui/index.html |
| Zipkin | http://localhost:19411 |
| Prometheus | http://localhost:19091 |
| Grafana | http://localhost:13001 — utilisateur etudiant, clé GRAFANA_PASSWORD dans .env |

## Livraison et soutenance

- [Exigences et preuves, ligne par ligne](docs/REQUIREMENTS.md)
- [Architecture et limites](docs/ARCHITECTURE.md), [contrats API](docs/API.md)
- [Scénario de démonstration et pannes](docs/DEMONSTRATION.md)
- [Présentation française PowerPoint](docs/presentation/Events-Microservices-Soutenance.pptx) et [PDF](docs/presentation/Events-Microservices-Soutenance.pdf), descriptions visibles, sans notes orateur
- [Défense du code](docs/SOUTENANCE.md), [journal de validation](docs/RUNTIME_JOURNAL.md)
- [Captures réelles](docs/evidence/screenshots/index.json) et [état de reprise](docs/CURRENT_STATE.md)

**Jira reste une étape externe non exécutée** : l'utilisateur a autorisé la création
du projet et la connexion possède les scopes lecture/écriture, mais ses outils ne
sont pas exposés dans cette session. Aucun ticket fictif n'est présenté.
Le [backlog](docs/backlog.csv) et la [demande de projet](docs/JIRA_PROJECT_REQUEST.json)
sont prêts pour cette création. Aucune note finale n'est garantie.

Pour arrêter sans perdre les données :
`docker compose -f microservices/compose.yml stop`.
Ne pas supprimer les volumes de démonstration.
