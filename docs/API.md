# Contrats HTTP

Base publique locale : http://localhost:18080/api. Basic Auth requis.
Les ports directs servent au diagnostic local ; ne pas les publier sur Internet.
Swagger : http://localhost:18081/swagger-ui/index.html et
http://localhost:18083/swagger-ui/index.html.

| Méthode | Chemin | Entrée / résultat |
| --- | --- | --- |
| POST | /participants | {nom,prenom} ; 201, UUID et instanceId |
| GET | /participants/{id} | Identité et instance ayant répondu ; 404 si absent |
| POST | /commands/roles/{id} | Crée le profil CQRS d'un participant existant ; 202 |
| PUT | /commands/roles/{id} | {tache:"SERVEUR"} ; 202 |
| DELETE | /commands/roles/{id} | Retire le rôle sans supprimer le participant ; 202 |
| GET | /queries/roles/{id} | {participantId,tache,revision} ; 404 si projection absente |
| GET | /catalogue/roles | Les quatre valeurs de l'enum |
| GET | /demo/participants/{id}?fault=none | Appel interservice avec identité/instance |
| GET | /demo/participants/{id}?fault=unavailable | Panne HTTP 503 contrôlée |
| GET | /demo/participants/{id}?fault=corrupt | Réponse invalide contrôlée |
| GET | /demo/participants/{id}?fault=slow | Délai six secondes, supérieur au timeout cinq secondes |

Les endpoints /demo existent uniquement si DEMO_FAULTS_ENABLED=true.
400 : contrat invalide ; 401 : identifiants absents/incorrects ; 404 : ressource
absente ; 409 : profil déjà enregistré ; 429 : limite dépassée, Retry-After: 1 ; 503 : dépendance indisponible.
504 : résultat de commande non confirmé après timeout ; relire avant de réessayer,
car l'écriture peut encore aboutir. Ne pas traiter ce cas comme une écriture annulée.
Les commandes nécessitent un profil enregistré avant affectation/retrait.

202 ne signifie pas « projection immédiatement visible ». Après une commande,
relire GET /queries/roles/{id} avec une attente bornée. Une affectation identique
ne produit aucun nouvel événement ; revision ne change pas.

Le client REST n'écrit aucune donnée Participant. Les réponses de fallback signalent
explicitement l'indisponibilité et ne prétendent pas retourner un cache existant.

## Extension événementielle

Tous les chemins ci-dessous sont sous /api et exigent Basic Auth sur la Gateway.
Les listes paginées renvoient {content,page,size,totalElements,totalPages} ;
page commence à zéro et size est compris entre 1 et 50.

| Méthode | Chemin | Contrat |
| --- | --- | --- |
| GET | /participants?q=&page=0&size=10 | Recherche nom/prénom, ordre stable |
| GET | /participants/summary | Compteur du répertoire |
| GET | /queries/roles/{id}/history?after=-1&size=20 | Vrai journal Axon, {content,hasMore,nextAfter} ; taille 1..50 |
| POST | /events | {title,startsOn,endsOn,capacity} ; 201 |
| GET | /events et /events/{id} | Liste paginée et détail |
| PUT | /events/{id} | Même entrée ; capacité >= inscriptions |
| DELETE | /events/{id} | Annulation logique ; 204 |
| POST | /events/{id}/registrations | {participantId} ; 201, 409 doublon/complet |
| GET | /events/{id}/registrations | Inscriptions conservées |
| GET | /events/{id}/registrations/{participantId} | Preuve d'éligibilité ; 404 si absente |
| DELETE | /events/{id}/registrations/{participantId} | Désinscription ; 204 |
| POST | /logistics/resources | {description,unitPrice,stock} ; 201 |
| GET | /logistics/resources et /logistics/resources/{id} | Catalogue paginé et détail |
| PUT | /logistics/resources/{id} | Modification ; stock >= réservations actives |
| DELETE | /logistics/resources/{id} | Archivage si aucune réservation active ; 204 |
| POST | /logistics/reservations | {eventId,resourceId,quantity} ; 201 |
| GET | /logistics/reservations?eventId= | Liste paginée, filtre facultatif |
| DELETE | /logistics/reservations/{id} | Libération logique ; 204 |
| POST | /feedback | {eventId,participantId,rating,comment} ; 201 |
| GET | /feedback?eventId= et /feedback/{id} | Liste filtrée/paginée et détail |
| PUT | /feedback/{id} | {rating,comment} |
| DELETE | /feedback/{id} | Retrait ; 204 |
| GET | /events/summary, /logistics/summary, /feedback/summary | Résumés propriétaires |
| GET | /statistics/live | Collecte REST ; aucune écriture |
| POST | /statistics/snapshots | Collecte complète puis persistance ; 201 |
| GET | /statistics/snapshots, /statistics/snapshots/{id}, /statistics/latest | Relevés indépendants des sources |

Dates au format ISO yyyy-MM-dd. Titre et description : 200 caractères maximum.
Noms : 100 caractères. Commentaire : 1..2000 caractères non blancs.
Prix non négatif, au plus dix chiffres entiers et deux décimales ; stock
0..1 000 000 ; quantité réservée 1..1 000 000 ; note 1..5.
Une annulation n'effectue pas de cascade interservice. Les relevés sont des
collectes séquentielles, pas un instantané transactionnel global.

L'historique Axon est vide pour un identifiant sans événement ; il n'invente
pas de profil. Ses événements exposent seulement séquence, type, rôle et
horodatage, jamais les métadonnées internes. Un curseur trop élevé donne une
page vide ; after doit être >= -1 et inférieur à Long.MAX_VALUE.
