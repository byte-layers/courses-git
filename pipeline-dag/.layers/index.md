---
title: "Stages ou DAG : quand un job démarre"
description: "Quand un job démarre : après tout son stage, ou dès que les jobs dont il a besoin ont fini (needs) ; et comment annuler un pipeline dépassé (interruptible)."
tags:
  - bit
  - gitlab
  - ci
difficulty: beginner
duration: 12
requires: "0.8.0"
contract:
  goal: "Expliquer quand un job démarre selon les stages ou selon needs, et ce qu'interruptible et l'annulation automatique évitent."
  level: beginner
  profile: [newcomer, professional]
  knows: ["un pipeline à stages (gitlab-first-pipeline)"]
  subject: ["stage", "needs", "DAG", "needs vide", "interruptible", "annulation automatique", "pipeline redondant"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

Le pipeline de la calculatrice (le petit projet Node du lab [Votre premier pipeline](https://byte-layers.com/fr/labs/gitlab-first-pipeline)) compte cinq jobs en trois stages et dure 7 minutes. Pourtant, aucun job ne travaille plus de 4 minutes. Ce bit montre où passe le temps perdu, comment `needs` le récupère, et comment `interruptible` évite de payer un pipeline que plus personne n'attend.

**Pour qui** : toute personne qui lit ou écrit un pipeline GitLab. Elle a écrit un pipeline à stages ([Votre premier pipeline](https://byte-layers.com/fr/labs/gitlab-first-pipeline)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (needs, interruptible, réglages des pipelines).

# Stages ou DAG : quand un job démarre

## 1 - Les stages : tout le stage attend

Un **stage** est un groupe de jobs ; les stages s'enchaînent dans l'ordre de la liste `stages:`.

```scene
lesson: assets/pipeline-dag.scene.json
step: stages
```

Les jobs d'un même stage tournent en parallèle, s'il y a assez de runners libres, et le stage suivant ne démarre que quand **tous** sont finis. Ici, `docs` n'a besoin que de `lint`, fini à la minute 2, mais il attend `unit` jusqu'à la minute 5. Le pipeline dure 7 minutes alors qu'aucun job n'en prend plus de 4 : le temps perdu, c'est l'**attente** entre stages.

## 2 - `needs` : partir dès que ses besoins sont prêts

Avec le mot-clé `needs`, un job nomme les jobs dont il a vraiment besoin.

```scene
lesson: assets/pipeline-dag.scene.json
step: needs
```

Dans `.gitlab-ci.yml`, les deux jobs du stage `package` nomment leur besoin :

```yaml
docs:
  stage: package
  needs: [lint]
  script: npm run docs

image:
  stage: package
  needs: [install]
  script: ./build-image.sh
```

Un job qui déclare `needs` part **dès que ces jobs ont fini**, sans attendre la fin de son stage. Les besoins forment un graphe orienté sans boucle, un **DAG** (*directed acyclic graph*). Ici, le pipeline passe de 7 à 5 minutes. Dans la page d'un pipeline, l'affichage **Job dependencies** dessine ces liens.

> ⚖️ **Remarque.** `needs` a un prix. `image` part avant la fin de `unit` : une image peut être construite pour un code dont les tests échouent, à ne pas publier avant leur fin. Et un job avec `needs` ne reçoit que les artefacts des jobs qu'il nomme.

## 3 - `needs: []` : partir tout de suite

Certains jobs n'ont besoin d'aucun autre : un scan qui lit seulement le dépôt, par exemple.

```scene
lesson: assets/pipeline-dag.scene.json
step: needs-vide
```

Avec une liste **vide**, `needs: []`, le job démarre dès la création du pipeline, quel que soit son stage. Le job `secrets` cherche des mots de passe oubliés dans le code : il est rangé dans le stage `test` pour que la page du pipeline le montre avec les tests, mais il tourne pendant `install` et a fini avant que les tests commencent.

## 4 - `interruptible` : annuler un pipeline dépassé

Ajoutons au pipeline de la calculatrice un job `deploy`, après les tests. Un développeur pousse un commit, puis un second une minute après. Le premier pipeline teste un code déjà remplacé.

```scene
lesson: assets/pipeline-dag.scene.json
step: interruptible
```

Tous les jobs sont interruptibles, sauf le déploiement :

```yaml
default:
  interruptible: true

deploy:
  interruptible: false
  script: ./deploy.sh
```

Un job `interruptible: true` peut être **annulé** quand un pipeline plus récent démarre sur la même branche. Il faut aussi cocher la case **Auto-cancel redundant pipelines** des réglages CI/CD du projet. Par défaut, GitLab annule le pipeline seulement si aucun job `interruptible: false` n'a démarré : un déploiement commencé va jusqu'au bout.

> ⚖️ **Remarque.** Annuler fait gagner des minutes de calcul, pas seulement du temps : sur les runners hébergés, chaque minute de job est comptée.

## 5 - À vous de lire un pipeline

```quiz
title: "Quand démarre ce job ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Sans needs, le job docs du stage package a besoin de lint (fini à 2 min) ; unit, du même stage que lint, finit à 5 min. Quand docs démarre-t-il ?"
    answers:
      - "À 2 min"
      - "À 5 min"
      - "À 7 min"
    correct: 2
    explanation: "Sans needs, docs attend la fin de tout le stage test, donc de unit."
  - prompt: "Même pipeline, avec needs: [lint] sur docs. Quand démarre-t-il ?"
    answers:
      - "À 2 min"
      - "À 5 min"
    correct: 1
    explanation: "Il ne dépend plus que de lint : il part dès que lint a fini."
  - prompt: "Un job de scan déclare needs: []. Quand démarre-t-il ?"
    answers:
      - "À la fin du stage précédent"
      - "Dès la création du pipeline"
      - "Jamais : la liste est vide"
    correct: 2
    explanation: "Une liste vide veut dire : n'attendre personne."
  - prompt: "Un nouveau commit arrive pendant que l'ancien pipeline déploie, avec un job interruptible: false déjà démarré. Que fait GitLab, réglage par défaut ?"
    answers:
      - "Il annule l'ancien pipeline"
      - "Il laisse l'ancien pipeline finir"
    correct: 2
    explanation: "Par défaut, un pipeline dont un job non interruptible a démarré n'est plus annulé."
```

## Récap

- Les **stages** s'enchaînent : un stage attend que tous les jobs du précédent aient fini.
- `needs` fait partir un job **dès que ses besoins ont fini** ; les besoins forment un **DAG**.
- `needs: []` fait partir un job dès la création du pipeline.
- `interruptible: true` et **Auto-cancel redundant pipelines** annulent un pipeline dépassé ; un job `interruptible: false` déjà démarré le protège.

La suite : [Construire une image dans un conteneur](https://byte-layers.com/fr/bits/container-build-in-ci).

> 📖 [needs](https://docs.gitlab.com/ci/yaml/needs/) · [needs: [] , démarrage immédiat](https://docs.gitlab.com/ci/yaml/needs/#immediate-start) · [Voir les dépendances](https://docs.gitlab.com/ci/yaml/needs/#view-dependencies-between-jobs) · [interruptible](https://docs.gitlab.com/ci/yaml/#interruptible) · [Auto-cancel redundant pipelines](https://docs.gitlab.com/ci/pipelines/settings/#auto-cancel-redundant-pipelines) · [workflow:auto_cancel](https://docs.gitlab.com/ci/yaml/#workflowauto_cancelon_new_commit)

```ack
J'ai compris
```
