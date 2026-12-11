# Suivi Jira réel — DS Microservices

Projet existant KAN, fourni par l’utilisateur : [ouvrir le tableau](https://ayyoubmkadmi3-1781120327650.atlassian.net/jira/software/projects/KAN/list).
Epic : [KAN-1](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-1). Neuf tâches liées, assignées à Ayyoub Mkadmi.

Tous les éléments sont Done après vérification des livrables et lecture des
statuts dans Jira. Chaque élément possède un lien GitHub natif ; les tâches
contiennent les critères d’acceptation et les liens vers les preuves.

| Ticket | Périmètre | Statut |
| --- | --- | --- |
| [KAN-2](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-2) | Architecture Spring Cloud et frontières métier | Done |
| [KAN-3](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-3) | Répertoire Participant et base autonome | Done |
| [KAN-4](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-4) | Rôles Axon CQRS et erreurs distribuées | Done |
| [KAN-5](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-5) | Résilience et trois tentatives réellement mesurées | Done |
| [KAN-6](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-6) | Pannes physiques, reprise et persistance | Done |
| [KAN-7](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-7) | Postman et documentation OpenAPI | Done |
| [KAN-8](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-8) | Traces, métriques et dashboard Grafana | Done |
| [KAN-9](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-9) | Soutenance française et défense du code | Done |
| [KAN-10](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-10) | Lier Jira aux commits et vérifier la livraison | Done |

Preuve structurée : [jira.json](evidence/jira.json).
La liaison est rétrospective, créée le 11 décembre 2026 : les commits originaux
sont conservés, aucune date Jira n’est antidatée et aucune durée de travail
n’est inventée. Les nouveaux commits de livraison référencent KAN-10.

Le blocage HTTP 404 précédent est résolu ; jira-blocker.json est historique.
Le projet KAN a été réutilisé, sans créer de projet EVMS ou Atlas supplémentaire.

Validation technique : 38 tests Maven, 42 contrôles HTTP, 18 contrôles de panne,
12 assertions Postman et 11 contrôles OpenAPI/observabilité. La présentation
française contient vingt slides, des descriptions visibles et aucune note orateur.
