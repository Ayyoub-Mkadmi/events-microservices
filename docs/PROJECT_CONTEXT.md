> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

# Contexte du DS Microservices

Lire CURRENT_STATE.md pour les résultats et l'unique blocage Jira actuel.
Le fork personnel a été créé à la demande de l'utilisateur depuis le commit
initial de eventsProject, sans importer l'historique DevOps ultérieur.

Le module porte sur les rôles des participants. Tache reste un enum. Le code initial
est conservé, la nouvelle architecture réside dans microservices/. Les deux PDF
fournis imposent Spring Cloud, bases indépendantes, REST, résilience, observabilité,
load balancing et Axon/CQRS. La grille est sur 20 : 9 réalisation, 1 scénario,
3 excellence, 5 maîtrise, 2 Git/JIRA ; aucune note garantie.

L'utilisateur autorise les commits/pushs vers son fork et la création du projet
Jira. Cette dernière attend seulement que les outils du plugin soient exposés
dans une session actualisée. Ne pas redemander les autorisations déjà acquises.

Tous les services sont locaux, liés à 127.0.0.1. Les secrets restent dans .env
ignoré. Ne jamais publier d'informations d'accès, d'URLs signées ou de captures
inventées. Le support est français avec descriptions visibles et sans notes.
