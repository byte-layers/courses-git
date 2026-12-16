---
title: "GitLab CI : un pipeline plus rapide, retouche par retouche"
description: "Lab GitLab CI clé en main : lancer le pipeline lent de la calculatrice, puis le rendre plus rapide et moins répétitif par petites retouches données (un seul pipeline par changement, des jobs qui partent sans attendre, un cache npm, un modèle partagé dans un fichier inclus), en observant ce que chacune change."
tags:
  - lab
  - gitlab
  - ci
  - javascript
difficulty: intermediate
duration: 75
introTitle: "Le lab"
requires: "0.8.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Lancer le pipeline donné de la calculatrice et le rendre plus rapide par petites retouches (un seul pipeline par changement, des jobs qui partent sans attendre, un cache npm qui se réutilise, une configuration factorisée), en observant ce que chacune change."
  goal_verbs: [run, observe, configure]
  level: intermediate
  profile: [learner, professional]
  knows: ["pipeline-dag", "cache-vs-artifacts", "gitlab-runner"]
  subject: ["workflow:rules", "CI_PIPELINE_SOURCE", "CI_OPEN_MERGE_REQUESTS", "when: never", "pipeline de merge request", "needs", "interruptible", "annulation des pipelines redondants", "cache:key:files", "cache:policy", "default", "extends", "job caché", "!reference", "include:local", "Full configuration"]
  scaffold: kit
  scaffold_reason: "La calculatrice et chaque version du pipeline sont données : l'objet est ce que chaque mot-clé change à la vitesse et à la lisibilité du pipeline, pas l'application."
  exercise: given
  exercise_reason: "Chaque retouche se comprend en la voyant agir sur un vrai pipeline : l'apprenant lance la version donnée, trouve trois valeurs (la variable des merge requests ouvertes, la valeur de needs qui fait partir un job tout de suite, le fichier qui fait la clé du cache) et observe à chaque fois ce qui change : nombre de pipelines, ordre des jobs, durée, log du cache, configuration complète."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-16
---

La **calculatrice** est une petite application Node.js : des opérations (`add`, `subtract`, `multiply`), leurs tests et un script qui construit le code livré. Son pipeline GitLab CI, donné dans le kit, marche : il construit, vérifie la syntaxe, teste et livre une archive. Mais il est **lent** et il **se répète** : chaque job réinstalle les paquets depuis Internet, chaque stage attend que le précédent soit fini, et une merge request lance deux pipelines au lieu d'un.

Ce lab le rend plus rapide par petites retouches, une par étape. Chaque version du pipeline est **donnée** dans le kit : vous la lancez, puis vous lisez ce qui a changé dans GitLab, sur la page du pipeline ou dans le terminal. Chaque expérience 🧪 suit le même fil : **lancer**, **observer**, puis répondre à une question sur ce que vous avez vu ; avant les plus surprenantes, vous **prédisez** d'abord ce qui va se passer. Ces questions sont notées : elles valident la section. Trois valeurs sont à trouver vous-même : une variable de GitLab à l'étape 02, la valeur de `needs` à l'étape 03 et le fichier qui fait la clé du cache à l'étape 04.

| Étape | Ce que vous faites |
|---|---|
| 01 | Ouvrir le lab, publier la calculatrice et son pipeline lent sur un projet neuf |
| 02 | Voir une merge request lancer deux pipelines, puis n'en garder qu'un avec `workflow:rules` |
| 03 | Faire partir les jobs sans attendre leur stage avec `needs`, puis annuler un pipeline devenu inutile |
| 04 | Garder les paquets npm d'un pipeline à l'autre avec un cache, lire son log, puis changer sa clé |
| 05 | Ranger la configuration répétée dans un modèle, avec `extends`, `!reference` et `include`, puis ranger le projet |

**Niveau** : vous savez lire un `.gitlab-ci.yml` avec `stages`, `script`, `rules` et `artifacts`, et vous savez ouvrir une merge request. Les bits [Le pipeline en graphe](https://byte-layers.com/fr/bits/pipeline-dag) et [Cache ou artefact](https://byte-layers.com/fr/bits/cache-vs-artifacts) donnent les notions que ce lab met en œuvre ; [Le runner GitLab](https://byte-layers.com/fr/bits/gitlab-runner) dit où tournent les jobs. Le pipeline de départ, donné, est décrit à l'étape 01.

**Ce qu'il faut** : VS Code avec l'extension byte_layers, un compte gitlab.com avec une clé SSH enregistrée, Git et `curl`. Node n'est pas nécessaire sur votre poste : tout tourne dans le pipeline.

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Ce lab lance une quinzaine de pipelines ; les minutes de calcul de l'offre gratuite sont limitées ([page des tarifs](https://about.gitlab.com/pricing/)).

**Sous Windows**, utilisez le terminal **Git Bash**, livré avec Git, comme terminal de VS Code.
