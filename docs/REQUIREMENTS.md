> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

# Correspondance des exigences et des preuves

Sources : Énoncé DS Microservices (3 pages) et grille (1 page), fournis localement.
Ils ne sont pas redistribués ici. Les preuves ci-dessous concernent cette architecture,
pas le projet DevOps historique.

| Exigence | Réalisation | Preuve réelle |
| --- | --- | --- |
| Config Server | config-server et config-repository versionné | acceptance.json : configuration servie ; observability.json : politique chargée |
| Eureka | discovery-server | acceptance.json : Gateway, Rôle et deux instances Participant UP ; capture Eureka |
| Services métiers autonomes | participant-service et role-service | runtime-verification.json : processus/JAR distincts |
| Gateway : routage et sécurité | routes lb://, Basic Auth local | acceptance.json : 401 anonyme, cycle HTTP authentifié ; tests Gateway |
| MySQL indépendant par service | deux conteneurs, comptes et volumes | failure-scenarios.json : SHOW DATABASES et panne isolée |
| Communication synchrone REST | RestTemplate instrumenté, transport JDK | acceptance.json : échanges et identifiants des instances |
| Postman | collection v2.1 et runtime Desktop existant | postman-run.json : 12 requêtes et 12 assertions |
| Swagger | OpenAPI Springdoc des deux services | observability.json : documents et UI HTTP 200 ; captures |
| Zipkin | Micrometer Tracing / Brave et serveur Zipkin | acceptance.json : même trace dans Rôle et Participant ; capture avec traceId |
| Retry : 3 tentatives / 500 ms | Resilience4j ; aucun retry de statut implicite | acceptance.json : compteur réel = 3, délai 1,156 s pour deux pauses lors du run |
| Limiteur : 5 requêtes/s | RateLimiter par instance Rôle | acceptance.json : rafale, 5 succès / 7 refus 429 |
| Circuit breaker | seuil 50 %, minimum 4 appels, ouverture 10 s | acceptance.json : ouverture rapide puis sondes half-open réussies |
| Fallback | degraded=true, participant=null, HTTP 503 | acceptance.json et failure-scenarios.json |
| Indisponibilité de service | deux instances arrêtées, puis restaurées | failure-scenarios.json : panne réelle et récupération |
| Latence au-delà de 5 s | backend retardé de 6 s ; timeout 5 s par tentative | acceptance.json : fallback après 16,125 s lors du run |
| Réponses incorrectes | réponse contrôlée sans identité valide | acceptance.json : corruption rejetée et fallback |
| URL interservice incorrecte | override temporaire service-inexistant | failure-scenarios.json : panne réseau puis correction |
| Base inaccessible | arrêt réel MySQL Participant | failure-scenarios.json : commandes bloquées, projection indépendante lisible |
| Load balancing entre instances | Gateway et client Rôle utilisent LoadBalancer | acceptance.json : les deux instanceId observés sur les deux chemins |
| CQRS / Axon / MySQL | commandes, événements, aggregate et projection | cycle HTTP réel et tests Axon/JPA |
| Axon Server dans Docker | volume de journal persistant | failure-scenarios.json : redémarrage Axon puis commande suivante |
| Projecteur et @QueryHandler | tracking processor roles, projection JPA | acceptance.json : lecture MySQL après commande ; tests intégration |
| API Commandes / Requêtes | /commands/roles et /queries/roles | Swagger, Postman et acceptance.json |
| Test et validation | 38 tests, 42 acceptation, 18 pannes, 12 Postman, 11 observabilité | rapports et captures versionnés |
| Scénario | création, profil, affectation, remplacement, retrait, reprise | DEMONSTRATION.md, interface, scripts |
| Excellence | interface française, tests, preuves, idempotence, traçabilité, JAR identiques et UID 10001 | captures, runtime-verification.json ; appréciation de l'évaluateur |
| Git | fork initial, branche, commits structurés | historique réel et PR |
| Jira | connexion lecture/écriture confirmée ; création autorisée | **Non exécuté : outils absents de la session** ; demande et backlog prêts |
| Maîtrise code/cours | défense française et support visible | SOUTENANCE.md et présentation ; dépend de la maîtrise de l'étudiant |

Les fichiers JSON cités sont dans evidence/runtime/. Les durées et répartitions de
rafale décrivent le run conservé ; elles ne sont pas des garanties de performance.
Le cahier des charges Classroom manque : l'accord pédagogique sur ce périmètre
reste à confirmer indépendamment de la validation technique.
