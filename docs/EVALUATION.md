> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

# Grille DS Microservices et preuves

Les deux PDF fournis sont les références du devoir. Ils ne sont pas inclus ici :
documents de cours fournis localement, sans autorisation de redistribution.
Le cahier des charges d'équipe cité sur Classroom n'est pas disponible.

| Critère | Points | Livraison / preuve |
| --- | ---: | --- |
| Travail effectué | 9 | Spring Cloud, bases isolées, REST, Axon CQRS, résilience : 38 tests et validation Docker réelle |
| Scénario | 1 | 42 contrôles d'acceptation et 18 contrôles de panne/persistance réussis |
| Excellence | 3 | Interface française, tests, traces, dashboard, idempotence et documentation ; appréciation de l'évaluateur |
| Maîtrise code et cours | 5 | SOUTENANCE.md et défense fichier par fichier ; dépend de la maîtrise de l'étudiant |
| Git/JIRA | 2 | Fork authentique, branche et commits structurés ; Jira autorisé mais outils absents de la session |
| Total | 20 | Aucune note garantie |

## Énoncé, correspondances

Config Server : config-server et config-repository. Eureka : discovery-server.
API Gateway : gateway. Base indépendante : deux services MySQL dans compose.yml.
Communication : RestTemplate @LoadBalanced. Axon : aggregate, commandes, événements,
tracking projection et @QueryHandler ; Axon Server prévu en conteneur persistant.
Résilience : configuration centralisée 3 tentatives / 500 ms, 5 appels par seconde,
circuit breaker et fallback. Timeout lecture : 5 secondes. Zipkin/Micrometer/
Prometheus/Grafana : dépendances, configuration et vérificateur HTTP.
Postman et Swagger : collection versionnée et OpenAPI par service.

Le fichier product-service.yml cité dans l'énoncé est un exemple de configuration ;
le domaine livré est le module Participant/Tache du code initial.

## Suivi JIRA

Aucun accès JIRA n'est configuré et aucun compte/ticket n'est inventé.
backlog.csv est importable dans un projet JIRA autorisé. Les statuts décrivent
les travaux réels ; ils ne constituent pas une preuve d'utilisation de JIRA.
La liaison des tickets aux commits devra employer les vrais identifiants attribués.
