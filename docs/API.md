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
