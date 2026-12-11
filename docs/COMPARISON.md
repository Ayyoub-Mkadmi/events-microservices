# Comparaison avec l'application de référence

Source inspectée le 11 décembre 2026 :
[ouemnaa/event-management-microservices, develop](https://github.com/ouemnaa/event-management-microservices/tree/7eabcf68b3e8573029be88178cd42ee551de6203).
main et les branches microservices ont aussi été examinés. Aucun serveur tiers
n'a été lancé ; la présence de sources ou d'un rapport tiers ne prouve pas son
état d'exécution actuel. Aucun code, capture ou résultat tiers n'est réutilisé.

La référence contient des domaines Événements, Participant, Logistique, Avis et
Statistiques, une interface Angular, une vue d'historique CQRS et des outils
qualité/reprise. Son périmètre d'équipe dépasse le premier module individuel.
Son infrastructure DevOps est distincte des exigences du DS Microservices.

L'utilisateur a demandé une largeur comparable. Agora ajoute donc Événements/
inscriptions, Logistique/réservations, Avis/éligibilité, Statistiques persistantes
et une interface française unifiée. Participant/Rôle conserve son CQRS et reçoit
la recherche, la pagination et la lecture du journal réel Axon.

| Point examiné | Choix dans Agora |
| --- | --- |
| Couverture fonctionnelle | Six domaines métier et parcours complet |
| Communication / propriété | REST synchrone ; six bases et comptes indépendants |
| CQRS | Aggregate Rôle, événements Axon, projecteur et requêtes MySQL |
| Présentation de l'historique | API bornée et vue du vrai journal de rôles |
| Concurrence | Verrous sur capacité et stock ; contraintes d'unicité |
| Interface | Six espaces français, formulaires, tableaux, erreurs et relevés |
| Qualité | Tests Maven, agrégat JaCoCo et vérification réelle Edge/API |
| Résilience / monitoring | Politiques mesurées, pannes réelles, Zipkin et dix cibles Prometheus |
| SonarQube / cloud | Options distinctes ; aucune installation ou analyse fictive |

La conformité est jugée d'après les deux PDF fournis, pas d'après un nombre de
fichiers, de tests ou de services tiers. La grille attribue cinq points à la
maîtrise orale et trois à l'excellence ; les preuves et la défense restent
essentielles. Aucune note finale ne peut être garantie.
