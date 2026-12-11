# Agora — application événementielle complète

Le périmètre a été élargi à la demande de l'utilisateur. Les services fonctionnent
dans le même reactor Spring Boot/Spring Cloud et gardent leurs données séparées.
Le code initial est conservé à la racine ; la nouvelle application est sous
microservices/. Aucun code de l'application de référence n'a été importé.

## Propriété et contrats

| Domaine | Service / port local | Base autonome | Responsabilité |
| --- | --- | --- | --- |
| Identités | participant-service, 18081 et 18082 | participants, 13316 | Création, recherche paginée, résumé et instance |
| Rôles | role-service, 18083 | roles, 13317 + journal Axon | Commandes, événements, projection, historique |
| Événements | event-service, 18084 | event, 13318 | Dates, capacité, annulation et inscriptions |
| Logistique | logistics-service, 18085 | logistics, 13319 | Catalogue, stock, prix, réservations et libérations |
| Avis | feedback-service, 18086 | feedback, 13320 | Éligibilité, notes, commentaires et unicité |
| Statistiques | statistics-service, 18087 | statistics, 13321 | Agrégation REST et relevés persistants |

Config Server, Eureka et Gateway complètent dix instances applicatives
(Participant possède deux instances). Six MySQL, Axon, Zipkin, Prometheus et
Grafana portent le total prévu à vingt conteneurs. Les ports sont liés à
127.0.0.1. Chaque application et compte SQL accède à sa propre base uniquement.

## Parcours métier

1. Créer des participants dans le répertoire. Leur rôle global reste Tache.
2. Créer un événement avec dates cohérentes et capacité positive.
3. Inscrire une identité existante : appel REST Participant, puis verrouillage
   local de l'événement, contrôle du doublon et de la capacité.
4. Créer le matériel, son stock et son prix à deux décimales. Réserver une quantité
   disponible pour un événement existant et non annulé.
5. Publier un avis de 1 à 5 pour un participant réellement inscrit. Une contrainte
   SQL garantit un seul avis par couple événement/participant.
6. Consulter les statistiques en direct ou enregistrer un relevé. Le relevé
   conserve les valeurs et son horodatage dans une base indépendante.

L'interface à http://localhost:18080 organise ces étapes en six espaces français.
Elle affiche les erreurs, les états vides, les résultats paginés et les derniers
résultats HTTP. Les identifiants ne sont pas stockés dans le navigateur.

## Concurrence, montants et données historiques

Les inscriptions prennent un verrou PESSIMISTIC_WRITE sur l'événement avant
comptage et insertion. Les réservations et changements de stock verrouillent la
ressource. Deux requêtes concurrentes ne peuvent pas dépasser la capacité ou le
stock local. Les contraintes d'unicité et les versions JPA complètent ces règles.

BigDecimal représente les prix et totaux. Une réservation copie le prix unitaire
et la description du matériel : une modification ultérieure du catalogue ne
réécrit pas ses coûts. La libération est logique, conserve la réservation et rend
le stock disponible. Un matériel encore réservé ne peut pas être archivé.

Annuler un événement ne supprime pas ses inscriptions ou réservations. Les
libérations/désinscriptions sont explicites ; aucune cascade interservice n'est
prétendue. Un avis conservé reste lié aux UUID historiques. Les statistiques
comptent les événements/ressources conservés, les inscriptions présentes, le coût
des réservations non libérées et les avis non retirés. La moyenne est zéro en
l'absence d'avis.

## Résilience et cohérence distribuée

BusinessClient utilise RestTemplate @LoadBalanced instrumenté, le transport JDK,
un timeout de connexion de deux secondes, une lecture de cinq secondes, trois
tentatives avec deux pauses de 500 ms et un circuit par service distant.
Seuls les GET idempotents sont réessayés. Le circuit compte le résultat logique
après les tentatives. Les erreurs métier 404/409 ne deviennent pas des succès.

Les nouveaux pools Hikari limitent l'attente d'une connexion à deux secondes.
Une base indisponible ou une dépendance REST hors service produit une erreur
explicite. Les détails de connexion ne sont pas renvoyés au client.

Une collecte de statistiques échoue si une source requise échoue : aucun relevé
partiel n'est sauvegardé. Les relevés antérieurs restent lisibles sans ces
sources. Une collecte séquentielle n'est pas un instantané transactionnel global ;
des écritures concurrentes peuvent introduire un décalage entre les sources.

La vérification d'un événement distant et la réservation locale ne constituent
pas une transaction distribuée. Une annulation concurrente peut nécessiter une
réconciliation ; une Saga serait une évolution possible. Aucun protocole XA,
TLS de production, haute disponibilité globale ou contrôle individuel des
propriétaires d'avis n'est prétendu. Basic Auth protège la démonstration locale.

## Code à défendre

| Fichier | Explication à connaître |
| --- | --- |
| event/EventController et EventRepository | Validation, verrou événement, capacité, inscription |
| logistics/LogisticsController et ResourceRepository | Stock restant, verrou ressource, prix historique |
| feedback/FeedbackController et FeedbackRepository | Inscription distante, note, unicité SQL |
| statistics/StatisticsController et SnapshotRepository | Fan-out REST, calcul, persistance, lecture indépendante |
| support/BusinessClient et BusinessErrors | Retry GET, circuit par service, erreurs sans secret |
| role/RoleHistoryController | Lecture bornée du vrai journal Axon ; aucune métadonnée interne exposée |
| gateway/static/index.html | Navigation, formulaires, appels same-origin, rendu textContent |

Les chemins Java sont relatifs à src/main/java/tn/esprit/events du module
correspondant. Les 64 tests backend mesurés incluent de vraies transactions H2,
des requêtes MockMvc et des scénarios de concurrence ; les tests conteneurs et
Edge sont des preuves complémentaires, distinctes de la couverture JaCoCo.

## Reproduire et vérifier

Build.ps1 utilise le JDK et Maven déjà installés. Initialize-Environment.ps1
préserve les secrets existants et ajoute uniquement les clés manquantes.
Start.ps1 construit les images et attend les vrais endpoints et le routage.
Verify-All.ps1 doit être exécuté après le démarrage pour les preuves finales.
Ne jamais utiliser down -v ou supprimer les volumes pour refaire une démonstration.
