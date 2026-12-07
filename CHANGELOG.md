# Changelog

Un tag = une version publiée sur byte-layers.com. Les versions avant ce fichier sont dans les tags.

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
