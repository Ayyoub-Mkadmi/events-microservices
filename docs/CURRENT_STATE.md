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

Socle ajouté dans microservices/ : Maven multi-module Java 17, Spring Boot 3.4.5,
Spring Cloud 2024.0.2, Config Server, Eureka, Gateway, contrats et applications
Participant/Rôle. Le code initial reste à la racine, distinct de cette architecture.
Une compilation du socle a réussi avant son transfert ; la validation dans ce
nouveau dépôt et les services métier sont encore à réaliser.

Docker Engine est indisponible au diagnostic. Aucun conteneur lancé ni nouvelle
image téléchargée. Aucune preuve de fonctionnement MySQL/Axon/Zipkin n'est annoncée.
Java 22 et Maven existants sont utilisés pour compiler vers Java 17 ; aucune
installation de JDK ou Maven. Les dépendances Maven sont téléchargées au build.

Barème fourni : réalisation 9, scénario 1, excellence 3, maîtrise code/cours 5,
Git/JIRA 2. Total 20. Le barème DevOps de l'autre dépôt ne s'applique pas ici.
