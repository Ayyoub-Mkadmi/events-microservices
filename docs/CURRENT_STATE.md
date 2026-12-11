> Actualisation Jira, 11 décembre 2026 : Les outils Atlassian sont disponibles. Le site Jira retourne HTTP 404 : Site temporarily unavailable. Le connecteur ne propose pas la création de projets Jira. Aucun projet ou ticket créé. Réactiver le site et créer le projet logiciel EVMS dans Jira permettra de remplir le backlog préparé.
> Les mentions antérieures d’outils absents décrivent la session précédente.

# État de reprise — 11 décembre 2026

Dépôt personnel : https://github.com/Ayyoub-Mkadmi/events-microservices
Dossier : C:/Users/Ayyoub/FORMATIK/DevOps/events-microservices
Origine : mhbxii/pipeline_devops_igl5 ; base exacte de7dfdae59987cab76d18946bd8be8cd9cc3e1ff.
Branche de travail : feat/participant-roles-microservices. Commits structurés, aucun force-push.

## Résultats techniques réellement obtenus

- Code initial src/ et pom.xml inchangés ; aucun travail DevOps ultérieur importé.
- 38 tests Maven/Spring réussis : reactor complet puis tests ciblés du service Rôle
  après corrections, rapports Surefire/JaCoCo réels.
- 42 contrôles HTTP distribués réussis : rôles, Gateway, Eureka, LoadBalancer,
  config, CQRS, MySQL, erreurs 404/409, retry exact, circuit, 429, timeout et monitoring.
- 18 contrôles physiques réussis : bases isolées, arrêt MySQL, URL erronée,
  instances indisponibles, restauration, service recréé et journal Axon persistant.
- Postman Runtime de Postman Desktop 12.30.5 : 12 requêtes, 12 assertions réussies.
  Aucun Newman installé ; bundle temporaire dans .local, aucune donnée de compte lue.
- 11 contrôles supplémentaires : OpenAPI/Swagger, six vrais panneaux Grafana et politique effective.
- Douze conteneurs du projet en cours d'exécution ; services restaurés après les pannes.
- Interface : http://localhost:18080. Utilisateur etudiant ; secrets uniquement dans microservices/.env.
- Captures web authentiques ; support français généré par les scripts docs/presentation.
  Vérifier le rapport presentation/validation.json pour le résultat de génération.
- Preuves : docs/evidence/runtime et docs/evidence/screenshots. Aucun succès inventé.

## Correctifs importants pour la défense

Guava 14 empêchait le démarrage gRPC réel ; alignement à 33.4.8-jre et test dédié.
Retry HTTP automatique Apache et retry Cloud pouvaient multiplier les essais :
transport JDK explicite, Cloud retry désactivé dès bootstrap. Trois requêtes réelles
et deux pauses de 500 ms sont contrôlées par les compteurs HTTP.
Les erreurs Axon transportent CommandFailure : ROLE_NOT_FOUND / ROLE_EXISTS ;
elles donnent 404/409 au lieu de 500. CREATE_IF_MISSING protège l'enregistrement.
Un timeout de commande retourne 504 sans prétendre annuler une écriture éventuelle.

Les healthchecks ne suffisent pas au routage : Start.ps1 attend aussi la Gateway.
Les mesures Python utilisent 127.0.0.1 pour éviter le repli IPv6 lent de localhost.
Les pulls Docker ont nécessité un téléchargement vérifié depuis le cache public
Google, sans changer le daemon, le DNS système ou un miroir partagé.

## Jira — travail restant, déjà autorisé

L'utilisateur a installé Atlassian, autorisé l'accès à son compte puis explicitement
demandé : créer soi-même un projet Events Microservices et gérer le reste.
L'installation et les scopes Jira lecture/écriture sont confirmés.
La session active ne dispose toutefois d'aucun outil Atlassian/Jira dans ALL_TOOLS.
Ce n'est pas un manque d'autorisation utilisateur et il ne faut pas la redemander.
Aucun projet, ticket ou statut Jira n'est annoncé créé.

À la prochaine session disposant de ces outils :
1. Lire les ressources Atlassian accessibles et identifier le site Jira personnel.
2. Rechercher un éventuel projet Events Microservices avant toute création.
3. Créer un projet logiciel/board simple si absent ; proposition de clé EVMS, à vérifier.
4. Créer les tickets de docs/JIRA_PROJECT_REQUEST.json, joindre les vrais commits/preuves,
   puis transitionner uniquement le travail vérifié. Ne pas antidater ou réécrire Git.
5. Sauver les vrais URL/identifiants dans docs/evidence/jira.json, mettre à jour la
   dernière slide, README, REQUIREMENTS, CURRENT_STATE et la PR ; committer/pousser.

Le cahier des charges Classroom n'a pas été fourni. Le domaine retenu vient du
code initial et du périmètre Participant/Tache confirmé ; ne pas prétendre avoir
obtenu une approbation de l'enseignant ou une note garantie.

## Reproduire

Build.ps1, Initialize-Environment.ps1, Start.ps1 puis Verify-All.ps1 -WithPresentation.
Les outils sont déjà installés ; aucune installation système, action cloud,
publication d'image ou suppression de volume n'a été effectuée.
Ne pas intervenir sur les autres projets Docker ou le dépôt DevOps d'origine.
