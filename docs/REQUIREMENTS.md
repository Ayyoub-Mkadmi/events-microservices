# Correspondance des exigences et des preuves

Sources : Énoncé DS Microservices (3 pages) et grille (1 page), fournis localement.
Ils ne sont pas redistribués ici. Les preuves ci-dessous concernent cette architecture,
pas le projet DevOps historique.

| Exigence | Réalisation | Preuve réelle |
| --- | --- | --- |
| Config Server | config-server et config-repository versionné | acceptance.json : configuration servie ; observability.json : politique chargée |
| Eureka | discovery-server | acceptance.json : Gateway, Rôle et deux instances Participant UP ; capture Eureka |
| Services métiers autonomes | Participant, Rôle, Événements, Logistique, Avis et Statistiques | runtime-verification.json : dix processus/JAR, six bases |
| Gateway : routage et sécurité | routes lb://, Basic Auth local | acceptance.json : 401 anonyme, cycle HTTP authentifié ; tests Gateway |
| MySQL indépendant par service | six conteneurs, comptes et volumes | failure-scenarios.json : SHOW DATABASES et panne isolée |
| Communication synchrone REST | RestTemplate instrumenté, transport JDK | acceptance.json : échanges et identifiants des instances |
| Postman | collection v2.1 et runtime Desktop existant | postman-run.json : 31 requêtes et 34 assertions |
| Swagger | OpenAPI Springdoc des six services métier | observability.json : documents et UI HTTP 200 ; captures |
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
| Test et validation | 64 tests, 42 acceptation, 18 pannes, 64 plateforme, 27 Edge, 31 requêtes / 34 assertions Postman, 19 observabilité | rapports et captures versionnés |
| Scénario | création, profil, affectation, remplacement, retrait, reprise | DEMONSTRATION.md, interface, scripts |
| Excellence | interface française, tests, preuves, idempotence, traçabilité, JAR identiques et UID 10001 | captures, runtime-verification.json ; appréciation de l'évaluateur |
| Git | fork initial, branche, commits structurés | historique réel et PR |
| Jira | projet KAN, epic KAN-1 et tâches KAN-2 à KAN-10 | liens commits/preuves et statuts vérifiés dans evidence/jira.json |
| Maîtrise code/cours | défense française et support visible | SOUTENANCE.md et présentation ; dépend de la maîtrise de l'étudiant |

Les fichiers JSON cités sont dans evidence/runtime/. Les durées et répartitions de
rafale décrivent le run conservé ; elles ne sont pas des garanties de performance.
Le cahier des charges Classroom manque : l'accord pédagogique sur ce périmètre
reste à confirmer indépendamment de la validation technique.

## Périmètre étendu demandé

Événements/inscriptions, logistique/réservations, avis et statistiques complètent
Participant/Rôle : PLATFORM.md décrit les règles et limites. Le rapport
evidence/runtime/platform-acceptance.json vérifie 64 points réels, et
browser-verification.json 27 points Edge. La comparaison de référence est
documentée dans COMPARISON.md, sans import de code tiers.

## Excellence complémentaire vérifiée

SonarQube réel : gate global strict OK, zéro constat et zéro avertissement.
Captures Jira/Sonar authentiques intégrées au support français ; vingt éléments
Jira Done. Voir EXCELLENCE.md, evidence/sonar et evidence/jira.json.
