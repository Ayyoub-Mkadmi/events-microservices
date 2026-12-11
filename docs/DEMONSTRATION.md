# Parcours complet de soutenance — Agora

Durée indicative : huit à douze minutes. L'application est à
http://localhost:18080. Connectez-vous avec etudiant et le secret local .env.
Les données « Démo Agora » sont de vraies données, ajoutées sans supprimer
les enregistrements existants.

1. Tableau de bord : actualiser en direct, expliquer les sources indépendantes,
   enregistrer un relevé et distinguer son horodatage des mesures actuelles.
2. Événements : sélectionner le Forum de démonstration, montrer les inscriptions,
   puis créer un événement de capacité 1 et inscrire un participant. Un doublon
   ou un second participant doit être refusé par 409.
3. Participants : rechercher DémoAgora, sélectionner Amal, lire sa projection
   puis son journal Axon. Modifier son rôle et expliquer le 202 et la cohérence
   éventuelle. Refaire la même affectation pour montrer l'idempotence.
4. Logistique : choisir un matériel, observer stock/disponible, réserver une
   quantité pour l'événement puis essayer de dépasser le stock. Montrer le prix
   conservé, le total décimal et la libération qui rend le stock disponible.
5. Avis : sélectionner un participant inscrit, publier une note de 1 à 5,
   la modifier et expliquer l'unicité du couple événement/participant.
6. Statistiques : actualiser après ces opérations, enregistrer un nouveau relevé,
   puis ouvrir Grafana, Prometheus et une trace Zipkin.
7. Défense : ouvrir EventRepository.lock, LogisticsController.reserve,
   FeedbackController.create, StatisticsController.collect et RoleAggregate.
   Expliquer pourquoi REST ne constitue pas une transaction distribuée.

Pour les pannes, utiliser les rapports déjà obtenus et montrer un scénario
contrôlé avec restauration. Le run exhaustif peut durer plusieurs minutes :
Verify-All.ps1 -WithPresentation. Il ne supprime aucun volume.

Une annulation ne libère pas les réservations automatiquement. Nettoyer
explicitement les données créées pendant la soutenance : retirer l'avis,
libérer la réservation, désinscrire puis annuler l'événement. Conserver le
journal Axon et les relevés historiques.

Les détails du focus Participant/Rôle suivent.

# Démonstration et pannes

## Préparation

Exécuter Build.ps1, Initialize-Environment.ps1 puis Start.ps1, uniquement après
démarrage du Docker Desktop existant. La première exécution peut télécharger
des images publiques. Ne pas réutiliser les ports/bases du projet DevOps.
Ne jamais coller .env dans une capture ou un commit.

Attendre que les dix applications répondent et qu'Eureka affiche les deux instances
participant-service. Le cache et l'enregistrement peuvent demander une minute.
Exécuter ensuite `python microservices/scripts/verify.py` ; le rapport réel est écrit
dans microservices/.local/acceptance.json et ne contient aucun mot de passe.
Les 42 contrôles ont réussi sur la pile réelle. Exécuter ensuite verify_failures.py
pour les 18 contrôles physiques réversibles, run_postman.py pour la collection
avec le runtime Desktop installé, puis verify_observability.py pour les 19 contrôles
Swagger/Grafana/politique effective. Les rapports conservés sont dans evidence/runtime/.

## Scénario principal

1. Ouvrir l'interface française à localhost:18080 et saisir les identifiants locaux.
2. Créer Amal dans le répertoire. Conserver son UUID.
3. Enregistrer son profil de rôle (commande Axon).
4. Affecter SERVEUR, puis relire la projection jusqu'à SERVEUR, revision 1.
5. Réaffecter SERVEUR : pas de nouvel événement.
6. Remplacer par ANIMATEUR, puis vérifier la projection.
7. Retirer le rôle et constater que le participant existe toujours.
8. Montrer les événements dans Axon Server et les deux bases distinctes.
9. Répéter des lectures pour observer participant-1 et participant-2.
10. Montrer une trace traversant Gateway, rôle et participant dans Zipkin.

## Pannes reproductibles

| Défaillance | Action locale après démarrage | Résultat attendu, à vérifier |
| --- | --- | --- |
| Disponibilité | /api/demo/participants/{id}?fault=unavailable | Trois tentatives, pauses 500 ms, fallback 503 |
| Latence >5 s | Même route avec fault=slow | Timeout de chaque tentative, fallback après environ 16 s |
| Données erronées | fault=corrupt | Réponse refusée, aucune identité inventée |
| Réseau / URL erronée | Relancer role-service avec PARTICIPANT_BASE_URL=http://service-inexistant | Erreur de découverte ; retries et fallback ; remettre l'URL ensuite |
| DB indisponible | docker compose -f microservices/compose.yml stop participant-db | Erreur JDBC réelle ; readiness DB dégradée ; fallback |
| Circuit ouvert | Au moins quatre appels échoués | Échecs suivants rapides, raison CIRCUIT_OPEN |
| Récupération | Restaurer la dépendance et attendre dix secondes, puis deux sondes | Retour à des appels réussis |
| Quota | Plus de cinq appels simultanés au client participant | Certaines réponses 429 |
| Une instance arrêtée | stop participant-1 puis attendre la propagation Eureka | L'instance 2 continue après propagation ; risque transitoire documenté |

Les commandes stop/start concernent uniquement la pile events-microservices.
Pour la panne DB, rétablir avec `docker compose -f microservices/compose.yml start participant-db`.
Pour l'URL incorrecte : définir temporairement PARTICIPANT_BASE_URL dans .env puis
`docker compose -f microservices/compose.yml up -d --no-deps role-service`.
Retirer la variable et relancer ce seul service pour restaurer.
Ne pas utiliser down -v : cela détruirait les preuves de persistance.

## Persistance et observabilité

Après affectation et lecture réussies, redémarrer uniquement role-service et vérifier
le même rôle et la même revision. Puis contrôler les volumes et les événements Axon.
Un pod/conteneur « running » ne prouve pas ce comportement.

Prometheus : vérifier six targets UP. Grafana : consulter le dashboard provisionné
DS Microservices — rôles Participant. Zipkin : chercher role-service et ouvrir une
trace commune aux deux services métier. Les tests automatisés vérifient des contrats ;
seule cette démonstration prouve le fonctionnement réel distribué.

Pour arrêter sans perdre les données :
`docker compose -f microservices/compose.yml stop`.
