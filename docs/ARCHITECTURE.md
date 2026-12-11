> Architecture complète : PLATFORM.md décrit les six domaines et bases autonomes.
> Le focus Participant/Rôle ci-dessous explique le chemin CQRS préservé.

# Architecture et décisions

## Point de départ et contribution

Le fork est issu du commit initial de eventsProject, avec ses entités Event,
Logistics, Participant et Tache. Le code historique reste consultable à la racine.
Le nouveau module réutilise le domaine Participant/Tache, sans importer les travaux
DevOps postérieurs. Le cahier des charges Classroom manque : le choix du module
reprend le périmètre déjà établi avec l'utilisateur.

Le nouveau code est isolé pour éviter de casser les autres modules d'équipe.
Il ne prétend pas migrer automatiquement la base historique. Les noms et prénoms
proviennent du modèle initial ; le rôle est extrait vers un service spécialisé.

```mermaid
flowchart LR
 C[Interface / Postman] --> G[Gateway :18080]
 G --> P1[Participant instance 1]
 G --> P2[Participant instance 2]
 G --> R[Role Service]
 P1 --> PDB[(MySQL participants)]
 P2 --> PDB
 R -->|REST + LoadBalancer| P1
 R -->|REST + LoadBalancer| P2
 R -->|Commandes et événements| A[Axon Server]
 A -->|Tracking processor| R
 R --> RDB[(MySQL projection)]
 CF[Config Server] -. configurations .-> G
 CF -.-> P1
 CF -.-> P2
 CF -.-> R
 E[Eureka] -. découverte .-> G
 E -.-> R
```

## Responsabilités et données

Participant est la source de vérité pour l'identité et les noms. Le service Rôle
référence seulement son UUID : aucune jointure SQL ni relation JPA interservice.
Son aggregate applique RegisterRole, AssignRole et ClearRole. Les faits enregistrés
sont RoleRegistered, RoleAssigned et RoleCleared. Le rôle nul signifie « sans rôle »,
pas une cinquième valeur de l'enum.

Axon Server conserve le journal des événements. Un tracking processor alimente
role_projection dans MySQL ; son token de progression est persistant. Le QueryGateway
envoie FindRole au @QueryHandler. Une commande renvoie 202 après son traitement,
mais avant de garantir que la projection l'a rattrapée. La lecture peut donc retourner
temporairement 404 après la création ; le client doit attendre et relire.

L'aggregate ignore une affectation identique et un retrait déjà effectué. La projection
ignore les numéros de séquence déjà appliqués. Elle peut être reconstruite à partir
du journal, à condition de gérer explicitement ses tokens et son contenu ; aucune
suppression automatique de données n'est proposée.

## Résilience

Composition fonctionnelle explicite :
`RateLimiter(CircuitBreaker(Retry(appel REST)))`.
Une permission correspond à une requête logique et non à chaque tentative.
Le circuit compte l'échec final après les retries. Retry : trois tentatives au total,
500 ms entre tentatives. Une absence métier 404 n'est ni répétée ni comptée comme panne.
Le transport JDK est choisi explicitement : le client Apache sélectionné automatiquement
répétait les réponses 503. Un test contre un vrai serveur HTTP et les compteurs
des instances imposent exactement trois appels. Le retry interne LoadBalancer est
également désactivé. /actuator/info expose les paramètres non sensibles effectifs.
Les réponses mal formées, erreurs réseau et 5xx sont traitées comme indisponibilité.
Le client HTTP coupe une tentative après cinq secondes d'attente de lecture ;
une opération avec trois tentatives peut donc dépasser quinze secondes.

Limiter : cinq requêtes par fenêtre d'une seconde, par instance du service Rôle.
Ce n'est pas un quota global réparti. Circuit : quatre appels minimum, seuil d'échec
50 %, ouverture dix secondes puis deux sondes de récupération.

Le fallback de démonstration retourne degraded=true, participant=null et HTTP 503.
Une panne ne doit jamais inventer une identité ou accepter une écriture invalide.
Les commandes n'effectuent aucune écriture lorsque la vérification Participant échoue.

## Limites assumées

- Authentification Basic de laboratoire à la Gateway ; ports directs liés à localhost.
- Aucun TLS, SSO ni déploiement de production prétendu.
- Services de découverte/configuration uniques, donc pas de haute disponibilité.
- Validation d'un participant puis commande : pas de transaction distribuée.
  Le répertoire n'offre pas de suppression, ce qui évite ici une course de suppression.
- Les en-têtes de panne ne sont interprétés que si le profil de démonstration les active.
- JPA ddl-auto=update convient à cette démonstration ; une production demanderait des migrations.
- Le code initial utilise Java 8/Boot 2 ; la nouvelle architecture cible Java 17/Boot 3.
