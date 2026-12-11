# Contexte du DS Microservices

Lire CURRENT_STATE.md pour les résultats et les liens Jira réels.
Le fork personnel a été créé à la demande de l'utilisateur depuis le commit
initial de eventsProject, sans importer l'historique DevOps ultérieur.

Le périmètre est élargi explicitement par l'utilisateur le 11 décembre 2026 :
événements, inscriptions, logistique/réservations, avis et statistiques rejoignent
Participant/Rôle. Voir EXPANSION_PLAN.md. Tache reste un enum. Le code initial
est conservé, la nouvelle architecture réside dans microservices/. Les deux PDF
fournis imposent Spring Cloud, bases indépendantes, REST, résilience, observabilité,
load balancing et Axon/CQRS. La grille est sur 20 : 9 réalisation, 1 scénario,
3 excellence, 5 maîtrise, 2 Git/JIRA ; aucune note garantie.

L'utilisateur autorise les commits/pushs vers son fork et la gestion des tickets
dans son projet Jira existant KAN. Epic KAN-1, tâches KAN-2 à KAN-10 :
docs/evidence/jira.json. Ne pas créer de doublons ni antidater l'activité.

Tous les services sont locaux, liés à 127.0.0.1. Les secrets restent dans .env
ignoré. Ne jamais publier d'informations d'accès, d'URLs signées ou de captures
inventées. Le support est français avec descriptions visibles et sans notes.
