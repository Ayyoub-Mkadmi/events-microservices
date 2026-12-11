# Architecture exécutable du DS

Le parent Maven de ce dossier est indépendant du pom.xml initial à la racine.
Compiler l'architecture avec `mvn -f microservices/pom.xml clean verify` depuis
la racine, ou `scripts/Build.ps1` depuis ce dossier.

| Module | Responsabilité | Port hôte |
| --- | --- | ---: |
| config-server | Configurations centralisées, profil native versionné dans Git | 18888 |
| discovery-server | Annuaire Eureka | 18761 |
| gateway | Routage LoadBalancer, authentification, interface française | 18080 |
| participant-service x2 | Répertoire Participant et sa propre base | 18081 / 18082 |
| role-service | Axon CQRS, résilience, projection MySQL | 18083 |
| event-service | Événements, capacité et inscriptions | 18084 |
| logistics-service | Catalogue, stock et réservations | 18085 |
| feedback-service | Avis, éligibilité et unicité | 18086 |
| statistics-service | Agrégation REST et relevés durables | 18087 |
| service-support | Client REST résilient et erreurs communes, aucune donnée partagée | — |
| coverage-report | Agrégat JaCoCo des onze modules de code | — |
| contracts | Contrats REST et enum Tache, aucune entité JPA partagée | — |
| Axon Server | Routage Axon et journal des événements persistant | 18024 / 18124 |
| MySQL métier | Six serveurs, comptes et volumes distincts | 13316 à 13321 |
| Zipkin | Traces distribuées | 19411 |
| Prometheus | Scrape des dix instances applicatives | 19091 |
| Grafana | Dashboard provisionné | 13001 |

Les deux instances du répertoire partagent la base de leur service uniquement.
Les identifiants UUID de cette architecture sont indépendants des entiers de
l'application historique : aucune migration de données existantes n'est prétendue.

La configuration locale de démonstration active les pannes contrôlées. En dehors
de cette pile, DEMO_FAULTS_ENABLED est désactivé par défaut. Aucun accès HTTP autre
que localhost n'est publié. Le réseau Docker est réservé à cette démonstration.

Les versions sont épinglées pour une pile cohérente Java 17 / Spring Boot 3.4 /
Spring Cloud 2024, sans prétendre être les dernières versions de production.
Références :
[compatibilité Spring Cloud](https://github.com/spring-cloud/spring-cloud-release/wiki/Supported-Versions),
[Axon Spring Boot](https://docs.axoniq.io/axon-framework-reference/4.11/spring-boot-integration/),
[Resilience4j](https://resilience4j.readme.io/docs/getting-started-3).

Voir la [documentation principale](../README.md) et les [preuves réelles](../docs/VALIDATION.md).
