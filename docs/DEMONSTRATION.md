# Démonstration et pannes

## Préparation

Exécuter Build.ps1, Initialize-Environment.ps1 puis Start.ps1, uniquement après
démarrage du Docker Desktop existant. La première exécution peut télécharger
des images publiques. Ne pas réutiliser les ports/bases du projet DevOps.
Ne jamais coller .env dans une capture ou un commit.

Attendre que les six applications répondent et qu'Eureka affiche les deux instances
participant-service. Le cache et l'enregistrement peuvent demander une minute.
Exécuter ensuite `python microservices/scripts/verify.py` ; le rapport réel est écrit
dans microservices/.local/acceptance.json et ne contient aucun mot de passe.
Les 42 contrôles ont réussi sur la pile réelle. Exécuter ensuite verify_failures.py
pour les 18 contrôles physiques réversibles, run_postman.py pour la collection
avec le runtime Desktop installé, puis verify_observability.py pour les 11 contrôles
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
