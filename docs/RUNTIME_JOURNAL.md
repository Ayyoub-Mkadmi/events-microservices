# Journal de validation réelle — 11 décembre 2026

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

## Jira

L'utilisateur a installé Atlassian et autorisé la création d'un projet Events
Microservices. L'installation est confirmée par l'annuaire des plugins. Les outils
Jira ne sont toutefois pas encore exposés dans cette session active ; aucun projet
ou ticket n'est annoncé créé à ce jalon. L'autorisation reste acquise.
