# État du projet — 11 décembre 2026

Fork réel : https://github.com/Ayyoub-Mkadmi/events-microservices
Source : https://github.com/mhbxii/pipeline_devops_igl5
Base exacte : de7dfdae59987cab76d18946bd8be8cd9cc3e1ff (initial commit).
Le fork contient seulement la branche main initiale, sans les évolutions DevOps.
Branche de travail : feat/participant-roles-microservices.

L'utilisateur demande la réalisation du DS Microservices sur son propre fork,
à partir du code initial, avec des commits structurés. Le module retenu reste
l'affectation des rôles Participant, enum Tache. Le cahier des charges Classroom
n'est pas fourni ; ne pas prétendre avoir validé cette hypothèse avec l'enseignant.

Architecture implémentée dans microservices/ : Maven multi-module Java 17,
Spring Boot 3.4.5, Spring Cloud 2024.0.2, Config Server, Eureka, Gateway sécurisée,
répertoire Participant et Rôles Axon/CQRS. Bases MySQL distinctes dans Compose,
deux instances Participant, client REST résilient, interface française, Swagger,
Postman, Zipkin, Prometheus et Grafana configurés.

Validation finale : reactor clean verify SUCCESS, 34 tests sans échec/erreur/ignoré.
Tests HTTP de load balancing sur deux serveurs légers et intégration Spring/Axon
avec tracking/JPA-H2 réussis. Smoke JAR Config Server/Eureka réussi et processus
arrêtés. Compose valide. Code initial src/ et pom.xml inchangés ; build Java 8
initial SUCCESS. Détails et limites : VALIDATION.md.

Docker Engine est indisponible au diagnostic. Aucun conteneur lancé ni nouvelle
image téléchargée. Aucune preuve de fonctionnement MySQL/Axon/Zipkin n'est annoncée.
Java 22 et Maven existants sont utilisés pour compiler vers Java 17 ; aucune
installation de JDK ou Maven. Les dépendances Maven sont téléchargées au build.

Barème fourni : réalisation 9, scénario 1, excellence 3, maîtrise code/cours 5,
Git/JIRA 2. Total 20. Le barème DevOps de l'autre dépôt ne s'applique pas ici.

Prochaine intervention : démarrer Docker Desktop existant, puis lancement explicite
de microservices/scripts/Start.ps1 (build/pull d'images et conteneurs locaux).
Exécuter verify.py, puis scénarios de panne DB/URL et persistance documentés dans
DEMONSTRATION.md. Ne pas déclarer ces scénarios réussis avant leurs résultats.
Aucun accès JIRA configuré ; backlog importable fourni, aucun ticket fictif créé.
