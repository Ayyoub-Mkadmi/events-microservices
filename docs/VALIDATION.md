# Vérifications — 11 décembre 2026

## Résultat actuel de la livraison complète — 12 décembre 2026

64 tests Maven/Spring, sans échec, erreur ou test ignoré. Couverture JaCoCo
agrégée : 85,04 % lignes / 67,55 % branches sur onze modules, sans exclusions.
42 contrôles initiaux, 18 pannes/persistance, 64 contrôles de plateforme,
27 contrôles Edge, 31 requêtes / 34 assertions Postman et 19 contrôles
OpenAPI/Swagger/Grafana/politique effective : tous réussis.

Vingt conteneurs restaurés ; SHA-256 des dix JAR identiques aux artefacts
construits, UID 10001 ; ports publiés uniquement sur 127.0.0.1.
Six comptes SQL isolés, persistance des relevés après recréation du service,
panne MySQL Avis puis récupération et trace à travers cinq services vérifiés.

Vingt captures authentiques indexées par URL/date/SHA-256. Le support français
contient 33 slides/pages, descriptions visibles et zéro texte de notes orateur.
Rapports courants : evidence/runtime/ ; présentation : presentation/validation.json.
Jira : deux epics, dix-huit tâches et vingt liens GitHub natifs réels.

Le premier essai du vérificateur Edge a échoué en décodant un 202 sans corps :
défaut du vérificateur corrigé, pas un échec d'écriture. Le run complet a ensuite
réussi. Les captures attendent aussi la fin des rafraîchissements d'écran.

SonarQube réel : gate strict OK, zéro constat ouvert et zéro avertissement.
Couverture combinée 80,3 %, lignes 85,0 %, branches 67,5 %.
Les empreintes des sources sont vérifiées avant génération du support.
Voir EXCELLENCE.md et evidence/sonar/release.json.

Les sections suivantes conservent les étapes historiques du diagnostic.

## Build du fork

Commande : Maven 3.9.14 existant, JDK 22 existant, compilation cible Java 17 :
`mvn -B -ntp -f microservices/pom.xml verify`.

Résultat à 16 h 55 (Tunis) : BUILD SUCCESS pour les sept modules du reactor.
Tests Gateway, Participant, aggregate Axon, client résilient, projection JPA/H2
et contrat HTTP exécutés avec succès. Les rapports Surefire/JaCoCo sont générés
dans les répertoires target respectifs, ignorés par Git.

Deux défauts révélés puis corrigés pendant les tests : import Config Server
encore actif en tests isolés ; préfixe bcrypt absent pour le password encoder.
Les tests vérifient notamment trois tentatives, deux pauses de 500 ms,
la non-répétition des 404, le rejet des réponses corrompues, le circuit ouvert,
le refus de la sixième requête et l'absence de commande si la dépendance échoue.

## Configuration des conteneurs

`docker compose -f microservices/compose.yml config --quiet` : succès.
Secrets aléatoires générés dans microservices/.env (ignoré ; jamais affiché).
Existence des tags Docker vérifiée via l'API publique Docker Hub pour MySQL,
Axon Server, Zipkin, Prometheus et Grafana. Aucune image téléchargée.

## Limite initiale, levée ensuite

Docker Engine inaccessible (pipe dockerDesktopLinuxEngine absent).
Les conteneurs MySQL/Axon et l'architecture distribuée complète ne sont donc pas
encore lancés. Les tests H2 et MockMvc ne constituent pas une preuve MySQL,
de routage Eureka, de load balancing réel, de traces Zipkin ou de monitoring.
Le script d'acceptation devra produire son rapport réel après démarrage.

## Validation finale à 17 h 03 (Tunis)

Reactor clean verify : BUILD SUCCESS, **34 tests**, zéro échec/erreur/ignoré.
La Gateway est testée avec de vraies requêtes HTTP vers deux serveurs légers
découverts par SimpleDiscoveryClient : les deux instances reçoivent du trafic.
Ce test ne prétend pas utiliser Eureka ou une base MySQL.

Le test Spring/Axon complet désactive Axon Server et utilise le journal JPA/H2 :
commande REST, événement persisté, tracking processor et projection interrogée
via QueryGateway. Il complète les fixtures sans remplacer le test conteneur Axon.

Le démarrage complet a révélé un mélange de versions Resilience4j imposé par le
BOM Cloud ; import du BOM Resilience4j cohérent corrigé. Les commandes attendent
désormais leur Future : un timeout ne peut plus devenir un faux 202. Une réponse
504 précise que l'écriture peut encore aboutir. L'absence d'instance découverte
est transformée en indisponibilité réessayable, avec test dédié.

Smoke test des JAR réels : Config Server sert la configuration centralisée des
rôles et Eureka répond à /eureka/apps. Les deux processus lancés par le script
ont été arrêtés ensuite. Rapport : evidence/platform-smoke.json.

Code initial src/ et pom.xml : diff vide par rapport à de7dfda. Build original
Java 8/Maven offline : SUCCESS (pas de tests présents dans le code initial).
À cette étape initiale, la pile Docker restait non exécutée. Ce blocage est levé
par la validation réelle ci-dessus et le journal RUNTIME_JOURNAL.md.
