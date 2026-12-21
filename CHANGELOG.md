# Changelog

Un tag = une version publiée sur byte-layers.com. Les versions avant ce fichier sont dans les tags.

## gitlab-ci-delivery-challenge v3 : deux blocs de commande enfin visibles — 2026-12-21

Retouche de forme, sans changement de geste ni de contrôle : relecture des parties modifiées, pas de rejeu.

- **Introduction** : le bloc qui copie le kit s'affichait sur le site avec son libellé (`label:`) et la ligne `---` dans la commande, car le site rend l'introduction en markdown brut. Le libellé est retiré ; la phrase qui précède dit ce que fait la commande.
- **Pour finir** : l'étape n'avait aucune section, et le site y montrait `<!-- exec:0 -->` à la place du bloc qui supprime le jeton. Une section « Ranger le jeton et le projet » le porte maintenant, avec son titre.

Un libellé `label:` suivi de `---` reste pris en charge dans un bloc `exec` placé dans une section : les labs 5 à 8 en ont, ils s'affichent comme titre du bloc.

## Labs Python de GitLab CI : la suppression du token sans libellé — 2026-12-21

`gitlab-python-project-setup` v4, `gitlab-ci-python-first-pipeline` v6, `gitlab-ci-python-rules-dag` v6, `gitlab-ci-python-cache-reuse` v4, `gitlab-ci-python-security` v4. La ligne `label:` ajoutée aux blocs de suppression du token s'affichait sur le site comme une commande, et le bouton l'aurait lancée : les blocs `exec` n'ont pas de libellé. La condition passe dans la phrase qui précède (« Seulement si vous vous arrêtez là »).

## Labs Python de GitLab CI : un token GitLab facultatif dans toute la stack — 2026-12-21

`gitlab-python-project-setup` v3, `gitlab-ci-python-first-pipeline` v5, `gitlab-ci-python-rules-dag` v5, `gitlab-ci-python-cache-reuse` v3, `gitlab-ci-python-security` v3.

Le token facultatif du lab 3 (v4) passe dans les quatre autres labs. Sans token, gitlab.com accepte 60 lectures par heure pour une même connexion ; les labs en font de 20 à 60. À l'étape 01 de chaque lab, un pli fait créer un token personnel en lecture seule (`read_api`), rangé hors du clone ; les 47 vérifications l'envoient s'il existe, par l'entrée de `curl`, et disent quand la limite vient de GitLab (429), quand le token est refusé (401) ou n'a pas la bonne portée (403). Les labs 1 à 4 proposent de garder le token pour le lab suivant, le lab 5 le fait supprimer. Au lab 1, une vérification contrôle sans connexion que les issues restent visibles de tous. Sans token, les 47 vérifications donnent la même sortie qu'avant (comparées sur un projet de test le 2026-12-21).

## Labs Node de GitLab CI, v2 : un jeton de lecture partout, des messages plus justes — 2026-12-20

`gitlab-ci-fast-pipeline`, `gitlab-ci-security-scans`, `gitlab-ci-build-image` et `gitlab-review-environments`, après une relecture indépendante demandée par Boris.

- **Les quatre labs** : `pipeline.sh` dit quand GitLab refuse le jeton (expiré, mal copié) au lieu de parler de visibilité, et n'envoie le jeton qu'en HTTPS, à un hôte nommé gitlab.
- **`gitlab-ci-fast-pipeline`, `gitlab-ci-security-scans`, `gitlab-review-environments`** : le jeton de lecture devient **nécessaire**. La v1 disait que le lab marche sans ; c'est faux, GitLab refuse sans connexion le log d'un job et la liste des environnements.
- **`gitlab-ci-build-image`, `gitlab-review-environments`** : le jeton (facultatif dans le premier) est créé en 01.2 et supprimé en 05.3 ; le tag contient le `.gitignore` qui rend vraie la phrase « Git l'ignore ».
- **`gitlab-ci-build-image`** : 04.1 et 04.2 vérifient que l'expérience a été jouée puis annulée.
- **`gitlab-review-environments`** : les messages de l'étape 04 ne disent que ce qui est vérifié ; le lab 5 est cité au niveau attendu.
- **`gitlab-ci-fast-pipeline`, `gitlab-ci-security-scans`, `gitlab-review-environments`** : les messages d'échec orientent sans donner la valeur à trouver.
- **`gitlab-ci-security-scans`** : l'objectif du contrat couvre l'étape 06.

Outils essayés contre les projets de rejeu de la v1 sur gitlab.com (avec, sans, et avec un mauvais jeton) ; pas de nouveau rejeu entier, les gestes du lab n'ont pas changé.

## gitlab-ci-delivery-challenge v2 : des contrôles qui lisent ce qui est publié — 2026-12-20

Relecture indépendante des choix de la v1, demandée par Boris. Les contrôles 02, 03 et 04 lisent le `.gitlab-ci.yml` de `main` sur GitLab, et non plus le fichier local : un travail non poussé ne passe plus. Le contrôle 02 demande que les tests eux-mêmes partent sans attendre la construction ; `needs: []` sur la seule syntaxe ne suffit plus, sauf si la commande de test est dans un modèle étendu. La solution de la tâche 1 ne montre plus le `needs` et le cache de la tâche 2. Les prérequis citent les labs Node `gitlab-ci-fast-pipeline` et `gitlab-ci-security-scans` au lieu des labs Python. Une phrase dit quoi faire si l'image de base du `Dockerfile` vieillit. Contrôles 01 à 04 joués contre le pipeline final du rejeu de la v1 sur gitlab.com, et quatre cas justes ou faux du contrôle 02 joués en local ; pas de nouveau rejeu entier.

## stacks/gitlab-ci v5 : les labs Node, du pipeline rapide à la livraison — 2026-12-20

Le stack accueille les cinq contenus Node (calculatrice) : `gitlab-ci-fast-pipeline` dans « Accélérer », `gitlab-ci-security-scans` dans une nouvelle couche « Sécuriser », `gitlab-ci-build-image`, `gitlab-review-environments` et le challenge `gitlab-ci-delivery-challenge` dans « Livrer ».

## gitlab-ci-python-rules-dag v4 : un token GitLab facultatif pour les vérifications — 2026-12-20

Sans token, gitlab.com accepte 60 lectures par heure pour une même connexion, et les vérifications du lab en font une quarantaine : une salle est bloquée dès deux personnes. Un pli de l'étape 01 fait créer un token personnel en lecture seule (`read_api`), rangé hors du clone. Les vérifications l'envoient s'il existe, sans l'afficher ni le mettre dans la ligne de commande, et disent quand la limite vient de GitLab. Le lab se termine par sa suppression. Essayé le 2026-12-20 sur gitlab.com, avec un token faux et un vrai.

## gitlab-ci-python-rules-dag v3 : des configurations à critiquer, un déploiement à commander — 2026-12-20

Contrat validé par Boris le 2026-12-20, premier essai des « gestes de l'apprenant à l'ère de l'IA ». Nouveau titre. Trois configurations données ont un défaut que GitLab ne signale pas, à trouver et à corriger : `workflow:rules` mal ordonné (deux pipelines), `rules:changes` qui oublie `.gitlab-ci.yml` (vert sans tests), `interruptible` qui coupe un déploiement. `deploy:prod` part d'une consigne écrite par l'apprenant ; `needs` s'écrit à la main, après une prédiction. Contrôles plus tolérants sur l'écriture YAML, et un message quand GitLab limite les requêtes. Rejeu complet sur gitlab.com le 2026-12-20 (91 s puis 63 s avec `needs`), qui a fait remplacer une expérience : passer de Python 3.13 à 3.14 puis revenir cassait le cache `.venv`. Le rattrapage du lab 4 télécharge désormais le fichier du tag `gitlab-ci-python-rules-dag/v2`, inchangé pour ses lecteurs.

## gitlab-ci-security-scans v1 : chercher les failles d'une app Node, puis bloquer le pipeline à un seuil — 2026-12-18

Lab clé en main (`exercise: given`, contrat validé par Boris le 2026-12-16), suite JS (calculatrice) des labs GitLab CI de GitOps J1. Quatre scans sur la calculatrice : dépendances (`npm audit`, Trivy `fs`), secrets (gitleaks, sur les fichiers puis sur tout l'historique, avec une fausse clé tirée au hasard), code (Semgrep, un `eval` sur une branche d'essai), puis le seuil qui fait échouer le pipeline (`--audit-level`, `--severity`, `--ignore-unfixed`) et la correction de lodash qui le remet au vert. En 06, chaîne d'approvisionnement : `npm audit signatures`, images épinglées par empreinte, et une empreinte altérée qui fait échouer le job sur « manifest unknown ». Les modèles *Jobs/SAST* et *Jobs/Secret-Detection* de GitLab sont en remarque ⚖️. Relecture notée 66,7 (grille v9), corrections et ajout de 06.2, relecture des parties modifiées. Rejeu complet sur gitlab.com le 2026-12-16 (runners partagés) : 01 à 06 verts, sorties réelles reprises dans le texte, capture du pipeline rouge prise au rejeu.

## gitlab-ci-fast-pipeline v1 : un pipeline plus rapide, retouche par retouche — 2026-12-18

Lab clé en main (`exercise: given`, contrat validé par Boris le 2026-12-16), suite JS (calculatrice) des labs GitLab CI de GitOps J1. Le pipeline donné passe de 134 s à 92 s en quatre gestes : `workflow:rules` (un seul pipeline par commit au lieu de deux quand une merge request est ouverte), `needs` (les jobs partent dès que leurs dépendances finissent), `interruptible` et l'annulation automatique, cache npm sur `package-lock.json`. En 05, factoriser avec `extends`, `!reference` et `include:local` ; les CI/CD Components en remarque ⚖️ (choix de Boris). `tools/pipeline.sh` montre la durée, les jobs et les lignes du cache par l'API, avec un jeton `read_api` facultatif. Relecture notée 70,2 (grille v9), corrections. Rejeu complet sur gitlab.com le 2026-12-16 (runners partagés) : 01 à 05 verts, durées mesurées, capture du graphe `needs`.

## gitlab-ci-delivery-challenge v1 : livrer la calculatrice, un pipeline GitLab complet sans guide — 2026-12-15

Challenge de fin des labs GitLab CI de GitOps J1 (contrat validé par Boris le 2026-12-07, preuve « verify + jeton read_api », calculatrice gardée comme cas). Cahier des charges en cinq objectifs : un pipeline par changement, `needs` et cache npm sur le lockfile, image du commit au registre sans dind, scans Trivy qui bloquent, review app par merge request qui s'arrête seule. Kit : la calculatrice sans pipeline et `tools/api.sh`, qui lit l'API avec un jeton en lecture seule rangé dans `atelier/.jeton-gitlab`. Six contrôles par l'API. Relectures notées 65 puis 76,7 (grille v9), corrections, puis relecture des parties modifiées. Rejeu complet sur gitlab.com le 2026-12-14 avec un runner local de groupe : les six contrôles sont verts sur deux merge requests, et le contrôle 01 échoue d'abord, comme il doit. `.gitignore` ignore désormais `atelier/`, comme le disent les labs 7 et 8.

## gitlab-ci-python-first-pipeline v4 : projet donné, expériences et observation — 2026-12-14

Contrat validé par Boris le 2026-12-13 (profil professional, modèle J1-1 du lab gitops adapté, `allow_failure` dans le sujet). Le rattrapage devient un pli « Récupérer le projet » dans 01.1 (bloc `<details>`, layers-platform#326), qui recrée le projet et protège `develop`. Huit expériences 🧪 avec questions d'observation : lire le log, changer d'image, faire échouer un test, deux stages sans cache, inverser les stages, `allow_failure`, `image` sous `default:`, cache sur un seul job. Schéma du cache et cinq captures prises au rejeu. Relecture notée regard neuf 80/100 (grille v9), corrections appliquées, puis relecture des parties modifiées. Rejeu complet sur gitlab.com le 2026-12-14 (pli compris, 30 blocs et contrôles verts, runners partagés), qui a corrigé six libellés ou sorties. Les labs 3 à 5 ont le même pli sur `main`, sans nouvelle version : leurs v2 restent publiées, avec `RATTRAPAGE.md`.

## gitlab-review-environments v1 : une review app par merge request, qui s'arrête seule — 2026-12-14

Lab clé en main (`exercise: given`, contrat validé par Boris le 2026-12-13), suite JS (calculatrice) des labs GitLab CI de GitOps J1. Un job donné publie une review app simulée par merge request (page statique servie par gitlab.io, sans serveur) dans l'environnement `review/$CI_COMMIT_REF_SLUG` (seule valeur à trouver en 02) ; l'apprenant l'arrête de trois façons : bouton Stop avec `on_stop` (03.1), `auto_stop_in` (03.2, délai à écrire), fusion de la merge request (03.3). En 04, deux déploiements simultanés, puis `resource_group` qui les met en file. En 05, pour aller plus loin, une vraie review app (conteneur Docker sur le poste) par un runner local qui emprunte le socket Docker.

Rejoué en entier sur gitlab.com (projet public, runner local pour 05), captures prises au rejeu ; relecture notée puis relecture des parties modifiées après rejeu. Non testé : runners partagés de gitlab.com, Windows. Limite : gitlab.com sert 60 requêtes non authentifiées par heure et par IP, pages gitlab.io comprises.

## gitlab-ci-build-image v1 : construire l'image Docker d'une app Node, la pousser au registre, la scanner — 2026-12-13

Lab clé en main (`exercise: given`, contrat validé par Boris le 2026-12-13), variante JS (calculatrice) des labs GitLab CI de GitOps J1. Le pipeline donné construit l'image avec BuildKit rootless, la pousse dans le Container Registry du projet sous le SHA du commit (seule valeur à trouver) et la scanne avec Trivy (image et Dockerfile). Sept expériences cassent exprès chaque maillon : `docker build` sans démon, construction sans poussée, poussée sans identifiants, image lancée en local, tags qui s'accumulent, image de base ancienne (le tag vulnérable reste au registre après le revert), Dockerfile sans `USER`. Rejoué en entier sur gitlab.com (runner local privilégié, les runners partagés étant coupés sur le groupe de test) ; relectures notées 63 puis 77,2.

## gitlab-ci-python-first-pipeline v3 : écrire le pipeline dans GitLab — 2026-12-08

Retours de Boris : la lecture des commandes et de l'image passe de 01.2 à 02.1 « Rappels sur le fonctionnement du pipeline » ; 02.2 fait écrire `.gitlab-ci.yml` dans l'éditeur de pipeline de GitLab (ouvert sur `develop`, modèle d'exemple effacé), puis `git pull` ; l'édition locale devient une remarque ⚖️. Squelette plus fourni : stage, job, image et première commande donnés, `stage` et deux commandes à écrire. Contrôle de 02.2 durci (il acceptait le squelette tel quel). Changement de geste : étapes 02 et 03 rejouées, relecture des parties modifiées (pas de note globale).

## Labs 2 à 5 du stack gitlab-ci-python v2 : rattrapage sur une page à part — 2026-12-08

Retour de Boris : le rattrapage (« si vous arrivez sans ce lab… ») encombrait la première étape de chaque lab. Il vit maintenant dans `stacks/gitlab-ci-python/RATTRAPAGE.md`, une section par lab, découpée en un bloc par intention ; chaque lab n'en garde qu'une phrase et un lien, ouvert dans un nouvel onglet. Lab 2 : « Par défaut, un job démarre dans un conteneur neuf ». Page rejouée sur GitLab CE 19.6.2 (rattrapages des labs 2 puis 5 : contrôle 01.1 du lab 2 vert, pipeline créé sur develop).

- `gitlab-ci-python-first-pipeline` v2, `gitlab-ci-python-rules-dag` v2, `gitlab-ci-python-cache-reuse` v2, `gitlab-ci-python-security` v2.

## gitlab-python-project-setup v2 : un bloc par intention — 2026-12-08

Retours de Boris sur la v1 : les blocs qui écrivaient quatre fichiers puis committaient (02.1), ou créaient la branche, ajoutaient la fonction, son test et publiaient (03.1), sont découpés en un bloc par intention, chacun avec sa phrase ; même découpage pour l'expérience `notes.txt` (02.2). « En tant que membre du projet avec les droits Owner » ; fin de 03.4 simplifiée (sans merge request, rien ne s'applique ni ne reste sur GitLab ; une merge request se consulte et peut lancer les tests). Corrections de relecture : sortie de `git status --ignored` juste (fichier dans `.pytest_cache/`), ⚖️ de la fusion locale à la fin de 03.3 et 03.4 « Mettre à jour le clone » en deux blocs, dossier et fichier `url` en deux blocs (01), branche protégée « par un git push », rôle Developer qui ouvre la MR sans la fusionner, branche source protégée jamais supprimée (vérifié). Rejoué sur GitLab CE 19.6.2 : 25 blocs et 7 contrôles en succès.

## Stack gitlab-ci-python v1 : les essentiels de la CI pour les pipelines GitLab, cas Python — 2026-12-08

Demande de Boris : une stack GitLab CI sur un petit outil Python (`ipconvert`, convertisseur IPv4 ↔ IPv6 volontairement trivial), tirée des chapitres J1-1 à J1-3 de gitops-lab-2606. Contrats validés par Boris le 2026-12-08 ; rejouée de bout en bout sur GitLab CE 19.6.2 (runner docker) ; relectures notées : 71,7 · 73,3 · 84,2 · 77,2 · 73,7.

- `gitlab-python-project-setup` v1 : groupe, projet, issues, premier commit et .gitignore, develop protégée, merge request qui ferme une issue.
- `gitlab-ci-python-first-pipeline` v1 : un job, un test cassé puis annulé, deux stages, un cache, la merge request qui montre le pipeline.
- `gitlab-ci-python-rules-dag` v1 : workflow:rules (un pipeline par commit), rules:if/changes/exists, job manuel, needs, interruptible.
- `gitlab-ci-python-cache-reuse` v1 : cache:key:files mesuré, rapport junit, job flaky, extends/!reference/include, resource_group, déploiement protégé.
- `gitlab-ci-python-security` v1 : flask 2.2.0 ajouté comme dépendance ancienne, pip-audit, Trivy, OSV-Scanner, Semgrep, Gitleaks, fichier de hashes, images épinglées, seuils de blocage.
- Stack `gitlab-ci-python` v1 (cite aussi `ci-cd-why`, `gitlab-runner`, `cache-vs-artifacts`, `pipeline-dag` et `sast-sca-secrets` de courses-code-quality).

## Bits agnostiques — 2026-12-08

Retour de Boris : un bit se lit dans n'importe quelle stack. Phrases qui nommaient le parcours ou la stack, supposaient un geste fait ailleurs ou reprenaient l'exemple d'un autre contenu, réécrites ; « La suite : » remplacé par un lien qui dit son sujet (règle et contrôle `bit-agnostic`, layers-platform#309).

- `container-build-in-ci` v3
- `gitlab-architecture` v4
- `pipeline-dag` v2
- `review-apps` v2
- `runner-configuration` v2
- `runner-executors` v4

## runner-executors v3, runner-configuration v1, container-build-in-ci v2, stack gitlab-ci v4 — 2026-12-07

Découpage validé par Boris (retour sur runner-executors : un bit répondait à deux questions à la fois).

- `runner-executors` v3 : où installer un runner et quel executor choisir. Deux questions séparées (où vit le runner, où tourne le job) ; scène « Machine, VM ou conteneur » refaite pour comparer la même chose dans les trois colonnes ; executors en deux groupes (évoluent, en maintenance), `instance` ajouté ; nouvelles sections « Pour et contre » (cinq stratégies) et « Quel executor, dans quelle situation » ; quiz par situations.
- `runner-configuration` v1 (nouveau) : config.toml (où il vit, relu tout seul, jeton), réseau du job, cache local ou distribué, donner Docker à un job (socket monté ou DinD), avec un extrait de réglage par section.
- `container-build-in-ci` v2 : prérequis `runner-configuration` ajouté.
- Stack `gitlab-ci` v4 : `runner-configuration` dans la couche « Comprendre ».

## runner-executors v2 — 2026-12-07

- Section 5 « Cache local ou cache distribué » (ex « Le cache appartient au runner ») : le cache distribué est présenté comme le cas courant (déjà en place sur les runners hébergés de gitlab.com, GCS), le cache local comme celui d'un runner seul ; récap, scène et explication du quiz alignés (retour de Boris).

## gitlab-architecture v3 — 2026-12-07

- Section 3 : la scène « Où ça tourne » gagne une troisième planche, « tout chez vous » : GitLab CE installé sur vos serveurs avec vos runners (retour de Boris) ; le texte le dit aussi et renvoie à la section 6.

## gitlab-architecture v2 — 2026-12-07

- Section 6 : la scène « Instance et runners » n'est plus une matrice (case « pas proposé » et en-têtes de colonne mal lus, retour de Boris) ; trois lignes, chacune l'instance à gauche et le runner qui vient la chercher à droite.
- Texte : « Sur gitlab.com, le runner reste à choisir ; sur votre instance, ce sont les vôtres. »

## gitlab-architecture v1, runner-executors v1, pipeline-dag v1, container-build-in-ci v1, review-apps v1, stack gitlab-ci v3 — 2026-12-07

Étapes 3 à 8 du parcours GitOps J1 (bits). Contrats validés par Boris le 2026-12-07 ; relecture notée
`layers-content-review` (grille v4) par un agent neuf pour chacun, corrections appliquées.

- `gitlab-architecture` : briques d'une instance, polling, runners hébergés ou à vous, portée, tags, offres.
- `runner-executors` : où installer un runner, executors, `config.toml`, réseau, cache, socket ou DinD.
- `pipeline-dag` : stages, `needs`, `needs: []`, `interruptible`.
- `container-build-in-ci` : isolation, BuildKit rootless, Buildah, seccomp, tags immuables (suit GitLab, pas le J1, sur `seccomp:unconfined`).
- `review-apps` : environnements dynamiques, arrêt, `resource_group`, infrastructure à la demande.
- Stack `gitlab-ci` v3 : ces bits dans « Comprendre », et deux couches « Accélérer » et « Livrer ». Les labs des étapes 4 à 9 viendront après leur rejeu sur gitlab.com.

## ci-cd-why v2 — 2026-12-07

Refonte pour le parcours GitOps J1 (stack `devops-intro` de byte-layers/courses-devops). Contrat validé par Boris le
2026-12-07 ; relecture notée `layers-content-review` (grille v4) : 83,3.

- Une scène par section (intégration continue, livraison et déploiement continus, le pipeline), quiz au plateau.
- Liens vers les bits du stack `devops-intro` (outils, au-delà de la CI/CD).
