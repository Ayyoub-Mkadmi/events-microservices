# Excellence — analyse et preuves supplémentaires

Demande du 12 décembre 2026 : compléter SonarQube, Jira et les captures de
présentation, en plus du frontend et des validations déjà réelles.

## Périmètre de l'analyse

Le reactor microservices comprend onze modules de code et son agrégat JaCoCo.
Le monolithe initial et les applications tierces restent hors périmètre.
Le scanner Maven 5.9.0.7382 utilise le JDK 22 existant, sans provisionner un JRE.
Les jetons ne figurent ni dans les arguments de commande, ni dans Git.

Le projet Compose agora-quality est indépendant des vingt conteneurs applicatifs.
Il utilise PostgreSQL 17 déjà disponible et une image officielle SonarQube
Community Build épinglée par digest. Nouveau stockage, port 127.0.0.1:19000.
Le contrôle bootstrap Elasticsearch désactivé concerne seulement cette instance
d'évaluation, conformément à la procédure officielle d'essai. Aucune modification
de sysctl, du daemon Docker ou d'une infrastructure partagée.

## Preuves à obtenir

- Vraie analyse Sonar, tâche de calcul terminée, mesures et findings exportés.
- Correction des problèmes pertinents, sans masquer le code ni abaisser les seuils.
- Lecture explicite des conditions du Quality Gate ; un premier gate vert sans
  nouveau code ne signifie pas absence de défaut sur l'ensemble du projet.
- Captures authentiques du dashboard Sonar, du tableau Jira et d'un ticket lié
  aux commits, intégrées au support français, sans notes orateur.
- Vérification de la restauration des conteneurs et de l'intégrité des données.

Les captures Jira requièrent une session web connectée. Le connecteur Jira permet
les vérifications API mais ne fournit pas une session navigateur authentifiée.
Une vue reconstituée à partir des API ne sera pas présentée comme une capture Jira.

Sources : [essai officiel](https://docs.sonarsource.com/sonarqube-community-build/try-out-sonarqube)
et [scanner Maven](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/scanners/sonarscanner-for-maven).
