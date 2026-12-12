> Périmètre élargi : lire PLATFORM.md pour les nouveaux domaines et leurs fichiers.
> Les sections suivantes détaillent le socle Participant/Rôle, conservé intégralement.

# Soutenance — contenu visible des diapositives

Support actuel : presentation/Events-Microservices-Soutenance.pptx et PDF,
20 diapositives générées depuis slides.json, descriptions visibles et aucune note
orateur. Les douze sections conceptuelles ci-dessous sont une fiche de défense,
pas la numérotation de ce support actuel. Voir presentation/validation.json.

Les descriptions ci-dessous sont destinées aux diapositives, sans notes orateur.
Les preuves de services encore non exécutés doivent être présentées comme attendues.

## 1 — Problème et scénario

Un organisateur attribue un rôle à un participant. Les rôles existants sont INVITE,
ORGANISATEUR, SERVEUR et ANIMATEUR. L'identité du participant et l'affectation ont
des responsabilités distinctes. La démonstration suit création, affectation,
remplacement et retrait, sans supprimer le participant.

## 2 — Du code initial aux services

Fork personnel issu du commit initial de eventsProject, sans les évolutions DevOps.
Les sources historiques restent à la racine. Le répertoire et les rôles sont
développés dans une architecture autonome, sans migration de données prétendue.

## 3 — Spring Cloud

Config Server fournit une configuration centralisée versionnée. Eureka annonce
les instances disponibles. Gateway expose les routes et protège l'API.
LoadBalancer choisit une instance du répertoire au moment d'un appel.

## 4 — Propriété des données

Les instances Participant partagent uniquement leur base dédiée. Rôle possède
une autre base pour ses projections. L'identifiant UUID constitue la référence
interservice ; aucune relation JPA ni jointure ne traverse une frontière réseau.

## 5 — CQRS

Commandes et requêtes suivent deux chemins. CommandGateway traite l'intention
via l'aggregate. Les événements deviennent le journal historique. Le projecteur
alimente MySQL ; QueryGateway interroge le modèle de lecture avec @QueryHandler.

## 6 — Aggregate et invariants

RoleAggregate empêche un rôle nul en affectation. Il ignore une affectation
identique et un retrait déjà réalisé. Les méthodes @EventSourcingHandler reconstruisent
son état ; le constructeur vide permet cette reconstitution.

## 7 — Cohérence éventuelle

Une réponse 202 confirme le traitement de la commande, sans promettre une projection
déjà actualisée. Le tracking processor peut être en retard. Le client relit avec
une attente bornée. revision correspond à la séquence d'événement appliquée.

## 8 — Résilience

Ordre explicite : RateLimiter, CircuitBreaker puis Retry. Trois tentatives,
500 ms de pause, cinq permissions par seconde. Le circuit mesure un appel logique
après ses retries. Une absence 404 est un résultat métier, pas une panne à répéter.

## 9 — Fallback honnête

Une panne retourne 503 et degraded=true ; aucune identité n'est fabriquée.
Une commande nécessitant une identité valide ne part pas si le répertoire est
indisponible. Le timeout est de cinq secondes par tentative, pas par opération entière.

## 10 — Traces et métriques

Micrometer mesure les requêtes et la résilience. Prometheus collecte les mesures,
Grafana les visualise. Zipkin permet de suivre le même traceId à travers les services.
Un dashboard provisionné ne prouve pas que la collecte fonctionne : montrer les targets.

## 11 — Validation et limites

JUnit/Axon Fixture testent les événements et les invariants. MockMvc vérifie les
contrats HTTP ; H2 vérifie la projection et le tracking processor en test.
Le scénario HTTP sur les conteneurs doit compléter ces preuves pour MySQL et Axon Server.
Architecture locale pédagogique, sans haute disponibilité ou sécurité production prétendue.

## 12 — Git, JIRA et démonstration

La branche est issue du commit initial et les commits sont séparés par responsabilité.
Présenter les vrais résultats et la provenance. Aucun ticket JIRA n'est créé fictivement.
Le suivi importable décrit le travail restant et son état réel.

# Défense du code

| Fichier | Explication à maîtriser |
| --- | --- |
| ParticipantController.java | Validation des entrées, UUID, distinction 400/404 et instanceId |
| ParticipantClient.java | Composition des décorateurs, timeouts, classification des erreurs |
| RoleMessages.java | Différence entre intention, fait enregistré et requête |
| RoleAggregate.java | Frontière de cohérence, invariants, event sourcing et idempotence |
| RoleProjection.java | Traitement asynchrone, séquence, reconstruction et @QueryHandler |
| RoleController.java | Pourquoi une commande répond 202 et une projection peut être retardée |
| SecurityConfiguration.java | Basic Auth local, hash bcrypt, API stateless et limites TLS |
| compose.yml | Bases et volumes isolés, réseau et ports liés à localhost |
| config-repository/role-service.yml | Configurations de résilience et processor Axon |
| verify.py | Preuve de comportement réel, attente bornée et échec explicite |

**CQRS implique-t-il plusieurs bases ?** Non. CQRS sépare les modèles/responsabilités ;
ici le journal Axon et la projection MySQL matérialisent cette séparation.

**Event sourcing est-il obligatoire pour CQRS ?** Non. Nous utilisons les deux avec Axon.

**Les deux instances partagent-elles une base ?** Oui, parce qu'elles appartiennent
au même service. Cela ne viole pas l'isolation entre services métier.

**Pourquoi pas une transaction distribuée ?** Elle couplerait les services.
Le répertoire ne permet pas la suppression dans ce périmètre ; une architecture
plus large demanderait une stratégie de cohérence et éventuellement une saga.

**Retry sur une écriture distante ?** Peut dupliquer une opération non idempotente.
Ici les retries concernent uniquement la lecture du répertoire.

**Le quota est-il global ?** Non, cinq requêtes/seconde par instance Rôle, par fenêtre.

**Que prouve H2 ?** Le mapping et le flux testé, pas la compatibilité MySQL complète.

**Pourquoi garder l'ancien src ?** Pour préserver la contribution d'équipe et montrer
la provenance. Le reactor microservices ne compile pas ce module historique.

**Pourquoi trois tentatives produisaient-elles six requêtes ?** Un retry implicite
peut exister sous Resilience4j : LoadBalancer ou Apache HttpClient. Le transport JDK
est maintenant explicite et le retry Cloud désactivé. Le test de transport emploie
un vrai serveur HTTP 503 ; le run Docker compte exactement trois appels et deux
pauses de 500 ms, sans se fier seulement au YAML.

**Pourquoi un 404 local devenait-il 500 avec Axon Server ?** La sérialisation d'une
exception ne préserve pas sa classe Java comme une exécution locale. CommandFailure
transporte des codes stables ROLE_NOT_FOUND/ROLE_EXISTS, mappés en 404/409. L'intercepteur
est enregistré au démarrage Axon pour éviter une dépendance circulaire de beans.

**Pourquoi CREATE_IF_MISSING ?** RegisterRole charge un aggregate existant ou en crée
un vide. Le handler peut rejeter explicitement un profil existant avant de tenter
d'écrire un événement de séquence zéro déjà présent.

**Un conteneur healthy suffit-il ?** Non. Eureka et les clients ont des caches.
Start.ps1 attend les healthchecks puis une réponse authentifiée via la Gateway.
Le test d'instance restante constate le service rendu sans promettre un délai
d'éviction précis dans tous les caches.

**Comment démontrer Jira ?** Ouvrir l'epic KAN-1 et les tâches KAN-2 à KAN-10
dans le projet KAN. Chaque tâche contient ses critères d'acceptation et les liens
vers les commits et preuves. Comparer avec evidence/jira.json. Ce suivi a été
créé rétrospectivement après validation ; les dates Git d'origine sont conservées.
Le statut Done signifie un travail vérifié, pas une note attribuée par l'enseignant.


## Défendre l'excellence et les preuves

**Que prouve le gate Sonar ?** L'analyse Java du commit 2ab46e8 et ses empreintes
produisent zéro constat ouvert et un gate global strict OK. Il ne garantit pas
l'absence de tout défaut ; l'édition Community limite l'analyse de sécurité.

**Pourquoi 80,3 % et 85,04 % ?** Sonar combine lignes et conditions de branchement.
JaCoCo 85,04 % mesure les lignes seules ; Sonar les arrondit à 85,0 %, et les
branches à 67,5 %. Il ne faut pas comparer ces pourcentages comme la même métrique.

**Pourquoi conserver un gate en échec ?** Il prouve l'itération : 18 constats,
puis un chemin URI restant, puis zéro. Le chemin est injecté depuis la configuration
centralisée au lieu d'être masqué. Aucune règle ni source métier n'est exclue.

**Comment montrer Sonar en direct ?** Exécuter quality_sonar.py start : les vingt
services applicatifs sont mis en pause ; Sonar et PostgreSQL démarrent sur leurs
propres volumes. Montrer le dashboard local 19000, puis restore --stop-quality
et wait_ready.py pour revenir à l'application. Ce sont deux modes de démonstration
adaptés au budget mémoire, pas vingt-deux services simultanés.

**Comment prouver la clôture Jira ?** Les deux epics et dix-huit tâches de KAN
sont Done après vérification et publication. Les captures Opera sont authentiques ;
la lecture API complète et vingt liens GitHub natifs sont conservés dans
[evidence/jira.json](evidence/jira.json). L'extension et l'excellence ont leurs
propres tickets, commits et dates réelles ; la partie initiale est rétrospective.
