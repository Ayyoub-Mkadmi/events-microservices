> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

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

**Que reste-t-il réellement pour Jira ?** L'accès lecture/écriture est autorisé et
confirmé, mais les outils ne sont pas chargés dans cette session. Aucune activité
Jira ne doit être inventée ; la demande du projet et les tickets sont préparés.
