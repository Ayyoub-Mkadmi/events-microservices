# Excellence — analyse et preuves supplémentaires

Demande du 12 décembre 2026 : compléter SonarQube, Jira et les captures de
présentation, en plus du frontend et des validations déjà réelles.

## Périmètre de l'analyse

Le reactor microservices comprend onze modules de code et son agrégat JaCoCo.
Le monolithe initial et les applications tierces restent hors périmètre.
Le scanner Maven 5.9.0.7382 utilise le JDK 22 existant, sans provisionner un JRE.
Les jetons ne figurent ni dans les arguments de commande, ni dans Git.

Le projet Compose agora-quality est indépendant des vingt conteneurs applicatifs.
Il utilise PostgreSQL 17 déjà disponible et une image officielle SonarQube
Community Build épinglée par digest. Nouveau stockage, port 127.0.0.1:19000.
Le contrôle bootstrap Elasticsearch désactivé concerne seulement cette instance
d'évaluation, conformément à la procédure officielle d'essai. Aucune modification
de sysctl, du daemon Docker ou d'une infrastructure partagée.

## Preuves obtenues et conservées

- Vraie analyse Sonar, tâche de calcul terminée, mesures et findings exportés.
- Correction des problèmes pertinents, sans masquer le code ni abaisser les seuils.
- Lecture explicite des conditions du Quality Gate ; un premier gate vert sans
  nouveau code ne signifie pas absence de défaut sur l'ensemble du projet.
- Captures authentiques du dashboard Sonar, du tableau Jira et d'un ticket lié
  aux commits, intégrées au support français, sans notes orateur.
- Vérification de la restauration des conteneurs et de l'intégrité des données.

Les captures Jira requièrent une session web connectée. Le connecteur Jira permet
les vérifications API mais ne fournit pas une session navigateur authentifiée.
Une vue reconstituée à partir des API ne sera pas présentée comme une capture Jira.

Sources : [essai officiel](https://docs.sonarsource.com/sonarqube-community-build/try-out-sonarqube)
et [scanner Maven](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/scanners/sonarscanner-for-maven).

## Résultat réel du 12 décembre 2026

Analyse du commit `2ab46e89cffbd50a20adb8906b2dd961d7ead61f` : tâche de calcul
SUCCESS, gate **Agora Excellence OK**, zéro bug, vulnérabilité, code smell ou
hotspot ouvert, zéro avertissement. Couverture combinée Sonar **80,3 %**,
lignes **85,0 %**, branches **67,5 %** ; duplication **0,0 %**.
JaCoCo fournit séparément 85,04 % lignes et 67,55 % branches avant arrondi.

Les 18 constats initiaux et l'itération stricte en échec sont conservés dans
[evidence/sonar](evidence/sonar). Aucun constat accepté ou supprimé, aucune
règle désactivée, aucune exclusion de source ajoutée, aucun seuil abaissé.
Le gate dédié porte sur le code global ; le gate Sonar par défaut reste intact.
Les empreintes des 69 sources Java et du XML JaCoCo relient la preuve au code.
Sonar Community fournit une analyse de sécurité limitée ; ce résultat ne prouve
pas l'absence de toute faille. Les parcours frontend sont vérifiés dans Edge,
séparément de l'analyse Java des onze modules.

## Reproduire et présenter

Depuis la racine du dépôt, avec Docker Desktop actif :

```powershell
python microservices/scripts/quality_sonar.py start --pause-application
python microservices/scripts/quality_sonar.py initialize
python microservices/scripts/quality_sonar.py gate
python microservices/scripts/quality_sonar.py scan --label release
python microservices/scripts/capture_sonar.py release
python microservices/scripts/quality_sonar.py restore --stop-quality
python microservices/scripts/wait_ready.py
```

L'image Sonar officielle est vérifiée par digest dans evidence/sonar/image-verification.json.
Le téléchargement de secours vérifie aussi chaque couche, sans installation système :

```powershell
python microservices/scripts/fetch_image.py sonarqube:community --manifest-digest sha256:3716d75ab09e213b7147a5cf672e6a47e754aa9d10bcd4f30c6a6af24c1687ac --blob-host mirror.gcr.io
```

La VM Docker dispose de 7,38 Gio : le mode qualité arrête temporairement les vingt
services du projet, puis les restaure sans suppression de volumes. Ne pas faire
fonctionner les deux modes ensemble sur ce budget mémoire. Un premier démarrage
concurrent a provoqué une erreur moteur 500 ; la reprise et les tests applicatifs
ont ensuite réussi. Aucun OOM n'a été établi et aucune réussite n'est inventée.

Dashboard qualité : http://localhost:19000/dashboard?id=agora-microservices pendant
le mode qualité. Le mot de passe administrateur et le jeton d'analyse sont protégés
par Windows DPAPI, hors Git ; `view_quality_credentials.py` ouvre une fenêtre locale
avec affichage masqué pour l'opérateur. Ne jamais copier les secrets dans une capture.
Les captures Jira utilisent la session Opera connectée de l'utilisateur, sans lire
ses cookies, jetons ou profils. Chaque capture publiée a été revue visuellement.
