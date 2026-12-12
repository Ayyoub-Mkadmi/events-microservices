# Grille DS Microservices et preuves

Les deux PDF fournis sont les références du devoir. Ils ne sont pas inclus ici :
documents de cours fournis localement, sans autorisation de redistribution.
Le cahier des charges d'équipe cité sur Classroom n'est pas disponible.

| Critère | Points | Livraison / preuve |
| --- | ---: | --- |
| Travail effectué | 9 | Spring Cloud, bases isolées, REST, Axon CQRS, résilience : 64 tests et validation Docker réelle |
| Scénario | 1 | 42 contrôles d'acceptation et 18 contrôles de panne/persistance réussis |
| Excellence | 3 | Interface française, tests, traces, dashboard, idempotence et documentation ; appréciation de l'évaluateur |
| Maîtrise code et cours | 5 | SOUTENANCE.md et défense fichier par fichier ; dépend de la maîtrise de l'étudiant |
| Git/JIRA | 2 | Fork authentique, branche et commits structurés ; deux epics et dix-huit tâches Jira liées aux commits/preuves (evidence/jira.json) |
| Total | 20 | Aucune note garantie |

## Énoncé, correspondances

Config Server : config-server et config-repository. Eureka : discovery-server.
API Gateway : gateway. Base indépendante : six services MySQL dans compose.yml.
Communication : RestTemplate @LoadBalanced. Axon : aggregate, commandes, événements,
tracking projection et @QueryHandler ; Axon Server vérifié en conteneur persistant.
Résilience : configuration centralisée 3 tentatives / 500 ms, 5 appels par seconde,
circuit breaker et fallback. Timeout lecture : 5 secondes. Zipkin/Micrometer/
Prometheus/Grafana : dépendances, configuration et vérificateur HTTP.
Postman et Swagger : collection versionnée et OpenAPI par service.

Le fichier product-service.yml cité dans l'énoncé est un exemple de configuration ;
le domaine livré est le module Participant/Tache du code initial.

## Suivi JIRA

Deux epics réels : KAN-1 et KAN-12. Dix-huit tâches couvrent le module initial et
l'extension complète. Les liens GitHub natifs et statuts sont relus dans Jira.
Voir JIRA.md et evidence/jira.json ; aucun historique antidaté.

## Extension et excellence

Six domaines, six bases, dix instances applicatives et interface française
unifiée. Les parcours incluent événements/inscriptions, stock/réservations,
avis éligibles et statistiques durables. Verrous locaux, BigDecimal, historique
réel Axon et dégradation explicite sont démontrables dans le code.

64 tests Maven ; 42 contrôles initiaux, 18 pannes/persistance, 64 contrôles de
plateforme, 27 contrôles Edge ; 31 requêtes et 34 assertions Postman ; 19 contrôles
d'observabilité. JaCoCo réel : 85,04 % lignes / 67,55 % branches sur onze modules.
SonarQube : gate strict OK, zéro constat ouvert, zéro avertissement, couverture
combinée 80,3 %. Analyse et captures authentiques : EXCELLENCE.md.
Ces preuves soutiennent l'excellence ;
elles ne remplacent pas les cinq points de maîtrise orale.
