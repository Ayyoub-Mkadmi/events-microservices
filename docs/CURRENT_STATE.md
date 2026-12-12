# État de reprise — Agora, 11 décembre 2026

Excellence supplémentaire en cours, demandée explicitement le 12 décembre :
SonarQube et captures Jira réelles dans la présentation. Voir EXCELLENCE.md.
KAN-19 et KAN-20 sont In Progress ; KAN-12 est rouvert pendant ce travail.
Sonar est validé ; API 42, Edge 27, Postman 31/34 et observabilité 19 repassés
après correction. Captures Sonar global et ticket Jira Done revues visuellement.
Intégration et publication du support final en cours.

Dépôt : https://github.com/Ayyoub-Mkadmi/events-microservices
Dossier : C:/Users/Ayyoub/FORMATIK/DevOps/events-microservices
Branche : feat/participant-roles-microservices ; aucune réécriture.
Base initiale exacte : de7dfdae59987cab76d18946bd8be8cd9cc3e1ff.
PR initiale #1 et extension #2 fusionnées ; main contient la livraison complète.
Fusion de l’extension : d64ab198a4fbc2719033dfd9877c2986a748b32d.

## Périmètre élargi et autorisé

L'utilisateur a explicitement demandé une application aussi large que la
référence develop. EXPANSION_PLAN.md et PLATFORM.md décrivent le périmètre.
Six domaines : Participant, Rôle, Événements/inscriptions, Logistique/réservations,
Avis et Statistiques persistantes. Tache reste un enum. Le code initial src/
et pom.xml reste inchangé ; aucune copie de code tiers.

## Résultats réels actuels

- 64 tests Maven/Spring réussis, zéro échec, erreur ou test ignoré.
- JaCoCo agrégé sur onze modules : 85,04 % lignes / 67,55 % branches, sans exclusions.
- 42 contrôles initiaux et 18 contrôles physiques de panne/persistance réussis.
- 64 contrôles de plateforme : concurrence MySQL, prix conservés, éligibilité,
  unicité, résumés cohérents, panne source, absence de relevé partiel, récupération,
  recréation Statistiques, six comptes SQL isolés, trace à travers cinq services.
- 27 contrôles réels Edge, aucun événement pageerror.
- Postman Runtime existant : 31 requêtes / 34 assertions réussies.
- 19 contrôles OpenAPI/Swagger/Grafana/politique effective réussis.
- Vingt conteneurs, dix instances applicatives et six bases autonomes.
- Données universitaires réelles : six participants, trois événements, neuf
  inscriptions, quatre ressources, six réservations et quatre avis de démonstration.
- Seize captures authentiques avec URL, date et SHA-256.
- Interface française complète : http://localhost:18080 ; utilisateur etudiant.
  Secrets uniquement dans microservices/.env ignoré.
- Présentation élargie validée : 28 slides/pages, descriptions visibles, aucune note orateur.
- SonarQube réel : gate strict OK, zéro constat ouvert, zéro avertissement.
  Couverture combinée 80,3 %, lignes 85,0 %, branches 67,5 % ; preuve du commit 2ab46e8.
  Mode qualité séparé pour respecter le budget mémoire Docker. Voir EXCELLENCE.md.

## Traçabilité et clôture

KAN-1 suit le socle initial et KAN-11 la comparaison/historique. KAN-12 suit
l'extension, avec KAN-13 à KAN-18. Les dix-huit éléments sont Done, après
publication des preuves/support et lecture finale des statuts. evidence/jira.json fait foi.
Les identifiants sont réels ; ne pas recréer de tickets.

Les SHA des dix JAR exécutés correspondent aux artefacts construits, UID 10001.
Livraison terminée : main, preuves, support et Jira sont publiés.
Reçu de publication : evidence/delivery.json. Aucune action technique en attente.
Les captures/tests ne doivent pas être annoncés à une date antérieure à leur
exécution. Le premier échec du vérificateur navigateur concernait le décodage
d'un 202 sans corps ; la correction n'a pas modifié l'application.

## Limites à défendre

Pas de transaction distribuée ; annulation et libération ne sont pas une cascade.
Les relevés REST séquentiels ne sont pas un instantané global atomique.
Basic Auth et ports de diagnostic sont adaptés au laboratoire local.
Le cahier des charges Classroom n'a pas été fourni ; aucune approbation
pédagogique ou note n'est garantie. Voir SOUTENANCE.md et PLATFORM.md.

## Reproduire

Build.ps1, Initialize-Environment.ps1 (conserve les clés), Start.ps1,
seed_demo.py puis Verify-All.ps1 -WithPresentation.
Aucune installation système, action cloud ou suppression de volume.
Ne pas modifier le dépôt DevOps d'origine ou les autres projets Docker.
