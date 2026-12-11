# eventsProject — DS Microservices

Fork personnel de [mhbxii/pipeline_devops_igl5](https://github.com/mhbxii/pipeline_devops_igl5),
créé depuis **de7dfdae59987cab76d18946bd8be8cd9cc3e1ff**, le commit initial.
Le code initial `src/` et son `pom.xml` sont conservés. Les évolutions microservices
se trouvent dans [microservices/](microservices/).

**Module : gestion des rôles des participants.** `Tache` conserve ses quatre valeurs :
INVITE, ORGANISATEUR, SERVEUR et ANIMATEUR. Le répertoire Participant et le service
Rôle sont autonomes, avec des bases MySQL distinctes. Le service Rôle applique CQRS
avec Axon Server, un aggregate événementiel et une projection JPA.

## Démarrage

Ouvrir PowerShell dans ce dépôt. JDK 17+ et Maven sont nécessaires ; les scripts
utilisent les outils déjà présents sur la machine de développement.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Build.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Initialize-Environment.ps1
# Démarrer Docker Desktop existant, puis :
powershell -NoProfile -ExecutionPolicy Bypass -File microservices/scripts/Start.ps1
python microservices/scripts/verify.py
```

Start.ps1 construit les images locales et télécharge les images publiques manquantes :
son lancement constitue une opération opérateur explicite. Aucun service cloud requis.
Prévoir environ 6 Gio de RAM pour la pile. Les secrets générés sont dans
`microservices/.env`, ignoré par Git. Ne jamais partager ce fichier.

Interface : **http://localhost:18080**. Nom utilisateur par défaut : `etudiant` ;
mot de passe local : clé DEMO_PASSWORD dans .env. L'API est protégée par Basic Auth
pour ce laboratoire lié à localhost. Une exposition externe exigerait TLS et un
mécanisme d'identité adapté.

## Documentation

- [Architecture et décisions](docs/ARCHITECTURE.md)
- [Scénario et pannes](docs/DEMONSTRATION.md)
- [API et cohérence CQRS](docs/API.md)
- [Préparation à la soutenance](docs/SOUTENANCE.md)
- [État réel et blocages](docs/CURRENT_STATE.md)
- [Résultats de validation](docs/VALIDATION.md)
- [Grille et preuves attendues](docs/EVALUATION.md)
- [Collection Postman](microservices/postman/events-microservices.postman_collection.json)

## État vérifié

Build du reactor et tests automatisés réussis le 11 décembre 2026.
La configuration Compose est valide. Docker Engine était indisponible :
le fonctionnement complet MySQL/Axon/Eureka/Zipkin/Prometheus/Grafana reste à
vérifier avec le script d'acceptation. Une configuration présente ne constitue
pas une preuve de service actif.

Les commits sont réels et séparés par responsabilité. Aucun ticket JIRA ni
résultat de démonstration n'est inventé ; la note finale appartient à l'évaluateur.
