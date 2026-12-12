# Journal de validation réelle — 11 décembre 2026

## Excellence demandée le 12 décembre

Premier démarrage qualité : le moteur Docker a retourné HTTP 500 avant tout
résultat d'analyse. Aucun succès Sonar n'est annoncé. Reprise de Docker Desktop
et restauration de la pile applicative à vérifier, puis analyse séparée avec
application temporairement arrêtée pour réduire la contention. Toutes les
données restent dans leurs volumes ; aucun seuil de qualité modifié.

SonarQube n'était pas installé. L'utilisateur demande explicitement SonarQube,
Jira et frontend avec preuves ; préparation d'une instance locale isolée.
Image officielle community identifiée par manifest linux/amd64
3716d75ab09e213b7147a5cf672e6a47e754aa9d10bcd4f30c6a6af24c1687ac.
Le pull Docker a rencontré un timeout TLS ; téléchargement vérifié en reprise
via miroir public, sans modification du daemon ou du DNS partagé.
Capture Jira authentique obtenue dans Opera signé, vérifiée visuellement ;
vue de travail avant clôture, à refaire une fois les tâches terminées.
Une capture de mauvais onglet a été immédiatement rejetée et supprimée.
Aucune capture non vérifiée n'est publiée comme preuve Jira.

## Clôture de l'extension

Les preuves complètes et le support de 28 slides sont publiés au commit 75c2f0b.
La lecture finale Jira confirme dix-huit éléments Done : deux epics et seize
tâches, avec dix-huit liens GitHub natifs vérifiés. Les corrections finales
documentaires n'altèrent pas les dix JAR ni les preuves d'exécution.

## Extension demandée après comparaison

Validation conteneur élargie réussie : 42 contrôles initiaux, 18 pannes/persistance
et 64 contrôles de plateforme. Les deux inscriptions concurrentes sur une place
donnent 201/409 sur MySQL réel. Réservations, coûts historiques, avis et dashboard
réussis. Arrêt de feedback-db : HTTP 503 explicite, aucun relevé partiel, relevé
antérieur lisible ; restauration réussie. Recréation statistics-service : même
relevé conservé. Six comptes SQL isolés vérifiés par SHOW DATABASES. Une trace
Zipkin contient les cinq services du fan-out Statistiques. Aucun volume supprimé.
JaCoCo agrégé sur onze modules : 85,04 % lignes, 67,55 % branches, sans exclusion
de classes métier ou bootstrap ; 64 tests réussis. SonarQube non exécuté.

Le reactor élargi compile et passe 64 tests Maven/Spring, zéro échec ou erreur.
Le premier run en comptait 55 ; le second ajoute recherche/pagination,
historique Axon et contrats du client REST. Les tests de concurrence passent
sur H2 : capacité événement et stock logistique. La vérification MySQL réelle
reste à exécuter. Quatre bases Docker dédiées créées, saines, sans altérer les
volumes précédents. L'interface française couvre six espaces de travail.

Référence inspectée en lecture seule : ouemnaa/event-management-microservices,
develop à 7eabcf68b3e8573029be88178cd42ee551de6203 ; clones ignorés sous .local.
L'utilisateur demande un périmètre aussi large : voir EXPANSION_PLAN.md.
Aucun code tiers exécuté ou importé. KAN-11 ouvert ; KAN-1 rouvert.
Recherche Participant et historique Axon ajoutés mais pas encore validés.

## Téléchargement et premier démarrage

Docker Desktop a été démarré par l'utilisateur, puis le lancement de la pile locale
du projet a été demandé explicitement. Aucun service cloud ou autre projet modifié.

Le pull Compose puis le pull séquentiel ont échoué sur le CDN Docker Hub
(TLS handshake timeout). Solution locale : scripts/fetch_image.py télécharge les
manifests publics depuis Docker Hub, les couches depuis son registre ou le cache
public Google mirror.gcr.io, vérifie les SHA-256, puis importe une archive Docker.
Aucun miroir global, DNS système, proxy ou daemon n'est reconfiguré.

Docker avec containerd réécrit le manifeste d'une archive importée : son Id ne doit
pas être confondu avec le digest de configuration source. Le script vérifie donc
aussi tous les diff_ids des couches et les paramètres d'exécution du config source.
Les transferts interrompus sont repris par plages HTTP de 4 Mio, puis le fichier
complet est contrôlé par SHA-256.

Deux bases MySQL ont démarré et leurs healthchecks authentifiés SELECT 1 réussissent.
Config Server, Eureka, Gateway et les deux instances Participant ont réellement
répondu UP par HTTP. Les images applicatives ont été construites avec les JAR du
reactor déjà vérifié. Grafana, Zipkin et Prometheus sont importés ; Axon est encore
en cours d'import à ce jalon. Ces constats ne prouvent pas encore le scénario CQRS.

Ajout de healthchecks applicatifs et dépendances service_healthy : la pile attend
désormais les services de configuration/découverte et les bases. Start.ps1 attend
la disponibilité avec une borne de 240 secondes. Le heap Zipkin est limité à 256 Mio.

## Connexion Axon et politique de retry

La première connexion réelle Axon a révélé Guava 14 dans le classpath gRPC.
Version Guava alignée à 33.4.8-jre dans dependencyManagement ; ajout d'un test qui
construit et utilise Metadata gRPC. Reactor clean verify réussi : 35 tests.
Le service a ensuite établi sa connexion réelle à axon-server:8124.

Le premier scénario CQRS a réellement créé un participant, réparti les lectures
sur les deux instances, enregistré le profil Axon, affecté SERVEUR et lu sa
projection MySQL. Le retrait a conservé le participant.

Un contrôle des compteurs HTTP a ensuite révélé six tentatives pour une panne,
au lieu de trois : retry automatique LoadBalancer imbriqué dans Resilience4j.
spring.cloud.loadbalancer.retry.enabled=false ajouté à la configuration centrale
Rôle. Le vérificateur exige maintenant exactement trois requêtes HTTP réelles.
La validation finale doit confirmer ce correctif et les scénarios restants.

Le contrôle effectif a confirmé zéro RetryLoadBalancerInterceptor, mais toujours
six requêtes : le transport Apache HttpClient sélectionné automatiquement répétait
lui-même chaque réponse 503. Le client utilise désormais explicitement
JdkClientHttpRequestFactory, sans retry de statut HTTP implicite. Un nouveau test
contre un vrai serveur HTTP 503 exige exactement trois appels ; Maven ciblé réussi.
Les hypothèses précédentes ne sont pas utilisées comme preuve du résultat final.

La configuration de retry est également fixée au bootstrap local pour que la
condition d'auto-configuration Cloud soit déterministe. /actuator/info expose
uniquement les paramètres non sensibles effectivement chargés et le nombre
d'intercepteurs de retry LoadBalancer. Les mesures du vérificateur utilisent
127.0.0.1 : le repli IPv6 de localhost ajoutait deux secondes sous Windows.

Deux erreurs métier traversant Axon Server arrivaient comme CommandExecutionException
et retournaient 500. Ajout de détails typés CommandFailure et d'un intercepteur
enregistré au démarrage Axon ; l'absence de profil est transportée comme
ROLE_NOT_FOUND. RegisterRole utilise CREATE_IF_MISSING et rejette un profil
existant comme ROLE_EXISTS avant toute séquence d'événement invalide.
Tests de fixture et de contrat ajoutés ; vérification Maven ciblée Rôle/contrats
réussie après les 35 tests du reactor complet.

## Jira — état de la connexion

## Acceptation distribuée réussie

42 contrôles HTTP réussis sur la pile réelle : catalogue initial, comptes Gateway,
Eureka avec deux instances Participant, configuration centrale, cycle CQRS complet,
404/409 transportés par Axon, projection MySQL et retrait sans suppression.
Les compteurs des serveurs Participant montrent exactement trois appels pour une
panne logique. Circuit ouvert rapide, récupération half-open, rafale 429 et timeout
sur réponse de six secondes vérifiés. Six targets Prometheus UP, datasource Grafana
saine, requête Grafana réelle et trace Zipkin commune aux deux services métier.
Preuve : evidence/runtime/acceptance.json. Les pannes physiques continuent ensuite.

## Jira — autorisation conservée

L'utilisateur a installé Atlassian et autorisé la création d'un projet Events
Microservices. L'installation est confirmée par l'annuaire des plugins. Les outils
Jira ne sont toutefois pas encore exposés dans cette session active ; aucun projet
ou ticket n'est annoncé créé à ce jalon. L'autorisation reste acquise.
La connexion Primary dispose bien de scopes Jira lecture/écriture ; aucune nouvelle
autorisation de compte n'est nécessaire. Le blocage porte sur les outils absents
de la session, pas sur un refus ou un mot de passe manquant.

## Pannes physiques et persistance réussies

18 contrôles réussis, avec restauration systématique des services : comptes SQL
isolés, arrêt MySQL Participant, commandes bloquées, projection Rôle toujours
lisible, restauration JDBC, URL interservice inexistante puis corrigée, rôle et
revision conservés à la recréation du service, nouvelle commande sur l'aggregate
reconstitué, arrêt des deux instances Participant, récupération, service rendu par
l'instance restante pendant l'arrêt de l'autre, puis redémarrage Axon Server.
Le journal a survécu et une commande suivante a produit INVITE, revision 3.
Le test d'instance restante observe le service rendu ; il ne mesure pas un délai
garanti d'éviction dans les caches Eureka. Les caches sont explicitement documentés.
Preuve : evidence/runtime/failure-scenarios.json. Aucun volume supprimé.

## Jira status update - 2026-12-11

Atlassian tools are available. Jira returns HTTP 404: Site temporarily unavailable. The connector exposes no Jira project creation operation. No project or issues have been created. Reactivate Jira and create the software project EVMS in its interface; the prepared backlog can then be populated.
Evidence: evidence/jira-blocker.json.

## Publication et reprise locale - 11 décembre 2026

Les commits originaux, jusqu’à 08ca3b7, sont publiés sur la branche
feat/participant-roles-microservices du fork personnel. Le transport Git HTTP
expirait ; publication des objets Git via API avec contrôle des SHA identiques
et mise à jour sans force. PR 1 actualisée et sortie du mode brouillon :
https://github.com/Ayyoub-Mkadmi/events-microservices/pull/1

Docker Desktop redémarré : douze conteneurs en cours d’exécution.
Compose --wait et wait_ready.py réussis : six applications saines et routage
Gateway authentifié prêt. Aucun volume supprimé. Présentation
actualisée : vingt pages, descriptions visibles, aucune note orateur, validation
PDF/PPTX réussie. Jira reste bloqué selon evidence/jira-blocker.json.

## Jira KAN réellement accessible et peuplé — 11 décembre 2026

Le lien fourni par l’utilisateur permet les appels Jira. Projet KAN existant vide
vérifié avant création. Epic KAN-1 créé en premier, puis neuf tâches KAN-2 à KAN-10
avec parent, assignation, critères et liens vers les commits/preuves. Huit tâches
techniques Done ; livraison KAN-10 et epic en cours jusqu’à publication finale.
Les anciennes mentions de blocage sont historiques. Aucun ticket antidaté.

## Jira et livraison finalisés — 11 décembre 2026

Intégration publiée au commit c1cb930, SHA original vérifié. Les dix liens GitHub
natifs sont relus. KAN-10 puis KAN-1 passent Done ; recherche JQL finale : dix
éléments, tous Done, neuf tâches ayant KAN-1 comme parent. Preuves dans jira.json.
Le support français actualisé est validé : vingt slides/pages, descriptions
visibles, aucune note orateur. wait_ready.py confirme de nouveau les six
applications saines et le routage authentifié. Aucun nouveau test technique
requis pour cette dernière actualisation documentaire.

## Interface et livraison élargie validées

Parcours Edge : 27 contrôles réussis, aucune erreur JavaScript. Postman Desktop
Runtime existant : 31 requêtes / 34 assertions réussies. Swagger des six services
métier et six panneaux Grafana : 19 contrôles réussis. Données universitaires
réellement ajoutées, sans effacer les données existantes. Seize captures vérifiées
par leur SHA-256. Support français de 28 slides/pages validé, descriptions
visibles, aucune note orateur ; schéma global et schéma CQRS relus visuellement.
Les dix JAR dans les conteneurs correspondent aux artefacts construits ; UID 10001.
Le premier échec navigateur venait du vérificateur qui décodait un 202 sans corps ;
correctif du vérificateur, puis run complet réussi. Une attente de rafraîchissement
complète garantit la cohérence des captures de tableaux.

## Livraison sur main

PR #2 fusionnée avec conservation des commits structurés : d64ab198a4fbc2719033dfd9877c2986a748b32d.
Arbre de la fusion identique à la livraison vérifiée. Reçu : evidence/delivery.json.
Le dernier commit documentaire consigne la fusion ; aucun JAR n’est modifié.

## 12 décembre 2026 — excellence : preuve de qualité obtenue

Analyse du commit 2ab46e8 : tâche SUCCESS, gate strict OK, zéro constat ouvert,
zéro avertissement. 80,3 % de couverture combinée ; baseline et itération en
échec conservées. Régression API 42, Edge 27, Postman 31/34 et observabilité 19
réussie après les corrections. Captures authentiques Sonar global et Jira KAN-18
Done avec lien GitHub revues visuellement. Support final en cours de publication.

## 12 décembre 2026 — clôture Jira réelle

Après publication du support validé de 32 slides au commit e30ad63, KAN-20
puis KAN-12 sont passés Done. La recherche Jira complète confirme vingt éléments
Done et vingt liens GitHub natifs. Capture finale de la liste revue sans popup
ni carte de profil ; ajout au support final de 33 slides en cours.

## 12 décembre 2026 — excellence livrée

PR #3 fusionnée sans réécriture : e2c64f8a39451f7a41af93f76bf459f2c52edee9.
Arbre main identique à la livraison vérifiée. Support 33 slides/pages validé,
vingt captures authentiques, vingt éléments Jira Done et vingt liens natifs.
Sonar gate strict OK, zéro constat ouvert et zéro avertissement. Application
restaurée, dix instances saines ; Sonar arrêté dans son mode dédié, volumes
conservés. Les identifiants restent hors Git ; code initial préservé.
Reçu final : evidence/delivery.json.
