# Vérifications — 11 décembre 2026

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

## Limite actuelle

Docker Engine inaccessible (pipe dockerDesktopLinuxEngine absent).
Les conteneurs MySQL/Axon et l'architecture distribuée complète ne sont donc pas
encore lancés. Les tests H2 et MockMvc ne constituent pas une preuve MySQL,
de routage Eureka, de load balancing réel, de traces Zipkin ou de monitoring.
Le script d'acceptation devra produire son rapport réel après démarrage.

La modification ultérieure de la page d'accueil et les vérifications CQRS
supplémentaires doivent encore faire l'objet d'un build final.
