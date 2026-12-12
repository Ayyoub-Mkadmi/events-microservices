# Agora — Gestion événementielle en microservices

Application complète issue du commit initial exact de eventsProject,
**de7dfdae59987cab76d18946bd8be8cd9cc3e1ff**. Le code initial `src/` et `pom.xml`
est préservé ; la nouvelle architecture est dans `microservices/`.

**Six domaines métier** : participants, rôles CQRS, événements/inscriptions,
logistique/réservations, avis et statistiques persistantes. Une interface
française unifiée organise le parcours complet. Aucun code tiers importé.

## Ouvrir l'application

Interface : **http://localhost:18080**. Utilisateur : `etudiant`.
Le mot de passe généré reste dans `microservices/.env`, ignoré par Git.
Les données universitaires de démonstration sont réellement persistées et
réutilisables. Les scripts préservent les données et secrets existants.

## Architecture

Gateway sécurisée, Config Server, Eureka, six services métier, deux instances
Participant, six bases MySQL autonomes, Axon Server, Zipkin, Prometheus et Grafana :
**dix instances applicatives et vingt conteneurs**.

| Domaine | Capacités |
| --- | --- |
| Participants | Création, recherche nom/prénom, pagination et sélection |
| Rôles | Enregistrement, affectation, remplacement, retrait, projection et journal Axon |
| Événements | Dates, capacité, modification, annulation et inscriptions |
| Logistique | Catalogue, stock, prix décimaux, réservations et libérations |
| Avis | Inscription obligatoire, note de 1 à 5, unicité et modification |
| Statistiques | Résumés REST, tableau de bord, relevés durables et historiques |

Les inscriptions et stocks sont protégés sous concurrence. Les prix réservés
restent inchangés après modification du catalogue. Une panne de source ne crée
pas de relevé statistique partiel ; les anciens relevés restent disponibles.

Voir [l'architecture métier et ses limites](docs/PLATFORM.md),
[les contrats API](docs/API.md) et [l'architecture technique](docs/ARCHITECTURE.md).

## Exécuter sous Windows

Prérequis : Docker Desktop démarré, JDK 17+ et Maven existants. Les scripts de
ce poste utilisent son JDK 22 et son Maven déjà installés ; aucune installation
système ni ressource cloud n'est effectuée.

```powershell
powershell -ExecutionPolicy Bypass -File microservices/scripts/Build.ps1
powershell -ExecutionPolicy Bypass -File microservices/scripts/Initialize-Environment.ps1
powershell -ExecutionPolicy Bypass -File microservices/scripts/Start.ps1
python microservices/scripts/seed_demo.py
```

Sur un autre poste avec Java/Maven configurés :
`mvn -B -ntp -f microservices/pom.xml clean verify`, puis initialiser .env et
utiliser Docker Compose dans microservices/. Les secrets existants sont préservés
lorsqu'on ajoute les clés des nouveaux domaines.

## Validation réelle

- **64 tests Maven/Spring**, sans échec, erreur ou test ignoré.
- JaCoCo agrégé sur onze modules : **85,04 % lignes, 67,55 % branches**,
  DTO et bootstrap inclus, sans exclusion de code métier.
- **42 contrôles initiaux**, **18 contrôles de panne/persistance**,
  **64 contrôles de plateforme** et **27 contrôles Edge** réussis.
- Postman Runtime : **31 requêtes et 34 assertions** réussies.
- **19 contrôles OpenAPI, Swagger, Grafana et politique effective**.
- **16 captures authentiques**, URL/date/SHA-256 dans leur index.

Les vérifications réelles couvrent notamment la concurrence MySQL, les doublons,
la capacité, le stock et les prix historiques, l'éligibilité des avis, six comptes
SQL isolés, une base source arrêtée puis restaurée, la persistance des relevés et
une trace passant par cinq services. Aucun volume n'est supprimé.

```powershell
powershell -ExecutionPolicy Bypass -File microservices/scripts/Verify-All.ps1 -WithPresentation
```

Cette commande injecte des pannes réversibles dans les seuls conteneurs du projet,
crée des données de validation identifiables et conserve les journaux immuables.
Les rapports courants sont dans [docs/evidence/runtime](docs/evidence/runtime).
SonarQube réel : gate strict OK, zéro constat ouvert et zéro avertissement.
Couverture combinée 80,3 % (lignes 85,0 %, branches 67,5 %).
Voir [EXCELLENCE.md](docs/EXCELLENCE.md) pour les preuves et le mode qualité séparé.

## Adresses locales

| Composant | URL |
| --- | --- |
| Interface / Gateway | http://localhost:18080 |
| Config Server / Eureka | http://localhost:18888 / http://localhost:18761 |
| Swagger Participant / Rôle | http://localhost:18081/swagger-ui/index.html / http://localhost:18083/swagger-ui/index.html |
| Swagger Événements / Logistique | http://localhost:18084/swagger-ui/index.html / http://localhost:18085/swagger-ui/index.html |
| Swagger Avis / Statistiques | http://localhost:18086/swagger-ui/index.html / http://localhost:18087/swagger-ui/index.html |
| Axon Server | http://localhost:18024 |
| Zipkin / Prometheus | http://localhost:19411 / http://localhost:19091 |
| Grafana | http://localhost:13001 — etudiant, GRAFANA_PASSWORD dans .env |

Tous les ports sont liés à 127.0.0.1. Les ports directs servent au diagnostic.
Pour arrêter sans perdre les données :
`docker compose -f microservices/compose.yml stop`.

## Livrables et soutenance

- [Exigences et preuves](docs/REQUIREMENTS.md), [grille d'évaluation](docs/EVALUATION.md)
- [Parcours de démonstration](docs/DEMONSTRATION.md), [défense du code](docs/SOUTENANCE.md)
- [Présentation PowerPoint](docs/presentation/Events-Microservices-Soutenance.pptx)
  et [PDF français](docs/presentation/Events-Microservices-Soutenance.pdf),
  descriptions visibles, sans notes orateur
- [Suivi Jira](docs/JIRA.md), [epic initial KAN-1](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-1)
  et [extension KAN-12](https://ayyoubmkadmi3-1781120327650.atlassian.net/browse/KAN-12)
- [Comparaison documentée](docs/COMPARISON.md), [journal](docs/RUNTIME_JOURNAL.md)
  et [état de reprise](docs/CURRENT_STATE.md)

Les statuts Jira sont fondés sur les preuves ; aucune activité antidatée ni
réécriture Git. Le cahier des charges Classroom de l'équipe n'a pas été fourni.
La maîtrise orale et l'appréciation de l'enseignant restent déterminantes ;
aucune note n'est garantie.
