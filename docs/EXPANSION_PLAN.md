# Extension de périmètre demandée — 11 décembre 2026

L'utilisateur demande une application aussi large que celle de l'équipe de
référence. Cette demande remplace la limitation initiale à Participant/Tache.
Tache reste un enum ; code initial conservé ; aucun code tiers importé.

## Livrables

- Participant/Rôle : recherche, pagination, CQRS et historique réel Axon.
- Événements : création, modification, annulation, capacité, inscriptions.
- Logistique : catalogue, stock, réservations/libérations et calcul décimal.
- Avis : notes de 1 à 5, inscription obligatoire, unicité événement/participant.
- Statistiques : agrégation REST et snapshots durables dans une base propre.
- Chaque service métier possède sa base et communique par REST, sans jointure
  interservice. La disponibilité des dépendances est signalée honnêtement.
- Interface française unifiée : événement → inscription → réservation → avis →
  tableau de bord. Validation, états vides et erreurs visibles.
- Tests métier/intégration, couverture JaCoCo réelle, HTTP/navigateur, pannes et
  restauration, Swagger/Postman, monitoring, captures et soutenance actualisés.

## Vérification et limites

La grille n'impose ni AWS/EKS ni SonarQube ; l'excellence est démontrée par le
produit et les preuves. Aucun déploiement cloud, installation système ou
changement d'infrastructure partagée. Images Docker déjà disponibles pour la
pile locale ; aucun volume supprimé. Contrats existants conservés.

Les résultats initiaux (38 tests et 42/18/12/11 contrôles) restent historiques
jusqu'à validation de l'extension. Ne pas annoncer de succès avant exécution.
Chaque étape est documentée dans Jira et RUNTIME_JOURNAL.md.
