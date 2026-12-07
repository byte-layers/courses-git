---
title: "Un environnement par branche"
description: "Une review app : un environnement créé pour une branche, avec son adresse, arrêté à la fusion ou après un délai, et un seul déploiement à la fois."
tags:
  - bit
  - gitlab
  - ci
difficulty: beginner
duration: 12
requires: "0.8.0"
contract:
  goal: "Expliquer ce qu'est une review app : un environnement créé pour une branche, avec son URL, arrêté à la fusion ou après un délai, un seul déploiement à la fois."
  level: beginner
  profile: [newcomer, professional]
  knows: ["ci-cd-why (livraison, déploiement)", "une merge request (gitlab-merge-requests)"]
  subject: ["environnement", "review app", "environnement dynamique", "URL d'environnement", "arrêt", "expiration", "resource_group", "coût des environnements oubliés", "environnement à la demande"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

Une équipe ajoute un bouton « Exporter » dans la branche `feat-export`. La relectrice lit le code, mais voudrait surtout **essayer** le bouton avant de fusionner. Ce bit présente la **review app** : une version de l'application déployée pour une branche, qui disparaît quand on n'en a plus besoin.

**Pour qui** : toute personne qui relit ou livre une application, technicienne ou non. Elle sait ce qu'est un déploiement ([CI/CD : automatiser les tests et la livraison](https://byte-layers.com/fr/bits/ci-cd-why)) et une merge request ([Les merge requests](https://byte-layers.com/fr/skills/gitlab-merge-requests)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (environnements, review apps, resource_group).

# Un environnement par branche

## 1 - Relire en voyant tourner

Relire une merge request, c'est lire le code modifié. Pour un changement visible, cela ne suffit pas toujours.

```scene
lesson: assets/review-apps.scene.json
step: relire
```

Une **review app** est l'application de la branche, déployée quelque part et ouverte d'un clic depuis la merge request. La relectrice voit le changement **comme un utilisateur** : le bouton est-il à sa place, le fichier exporté est-il juste ? Les personnes qui ne lisent pas le code, produit, design, métier, peuvent relire aussi.

## 2 - Un environnement par branche

Dans GitLab, un **environnement** est un endroit où une version tourne : la production en est un.

```scene
lesson: assets/review-apps.scene.json
step: par-branche
```

La branche `main` a un environnement fixe, la production. Une review app est un environnement **dynamique** : le pipeline le crée pour chaque branche et le nomme d'après elle, par exemple `review/feat-export`, avec la variable `$CI_COMMIT_REF_SLUG` : le nom de la branche, nettoyé pour servir dans une adresse. Son **adresse** suit le même nom ; GitLab l'affiche sur la page des environnements et dans la merge request.

## 3 - Comment elle s'arrête

Une review app n'a d'intérêt que le temps de la relecture : elle doit disparaître ensuite.

```scene
lesson: assets/review-apps.scene.json
step: arret
```

GitLab arrête l'environnement quand la branche est **fusionnée** ou **supprimée**. Un job d'arrêt, désigné par `on_stop`, démonte alors l'application ; avec les pipelines de merge request, il se déclenche aussi à la **fermeture** de la MR.

Le mot-clé `auto_stop_in` fixe un **délai** : passé `1 day` sans nouveau déploiement, l'environnement s'arrête. GitLab le vérifie toutes les heures, l'arrêt peut donc venir jusqu'à une heure plus tard. La page *Operate > Environments* permet aussi de l'arrêter à la main.

## 4 - Le coût des environnements oubliés

Un environnement qui tourne consomme, même si plus personne ne le regarde.

```scene
lesson: assets/review-apps.scene.json
step: oublis
```

Chaque review app occupe une machine, de la mémoire, parfois une base de données. Des branches abandonnées laissent derrière elles des environnements qui tournent pour rien, et la facture monte sans bruit. L'arrêt automatique, à la fusion et après un délai, garde le compte proche du nombre de branches actives.

> ⚖️ **Remarque.** Le délai se choisit selon le rythme de relecture : trop court, la relectrice trouve l'application arrêtée ; trop long, les oubliées s'accumulent.

## 5 - Un déploiement à la fois

Deux commits poussés coup sur coup lancent deux déploiements vers le même environnement.

```scene
lesson: assets/review-apps.scene.json
step: un-a-la-fois
```

Deux déploiements en même temps peuvent laisser l'application à moitié dans un état, à moitié dans l'autre. Le mot-clé `resource_group` donne un nom à la ressource partagée : un seul job de ce groupe tourne à la fois, les autres affichent qu'ils **attendent la ressource**. Le second déploiement passe ensuite, sur un environnement propre.

## 6 - Une vraie infrastructure, à la demande

Une review app peut tourner sur une machine existante, ou sur une machine créée pour elle.

```scene
lesson: assets/review-apps.scene.json
step: a-la-demande
```

Le pipeline peut **créer** une machine avec Terraform, un outil qui décrit l'infrastructure dans des fichiers et la crée chez un hébergeur, la **configurer** avec Ansible, y déployer la branche, puis tout **détruire** dans le job d'arrêt. On teste alors sur une infrastructure semblable à la production, payée seulement le temps de la relecture. La [documentation d'Ansible](https://docs.ansible.com/ansible/latest/getting_started/introduction.html) montre comment configurer une machine, celle de [Terraform](https://developer.hashicorp.com/terraform/intro) comment la créer.

> ⚖️ **Remarque.** Créer une machine prend plusieurs minutes à chaque nouvelle branche ; une machine partagée répond tout de suite, mais ressemble moins à la production.

```quiz
title: "Quelle review app ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "La branche feat-export est fusionnée dans main. Que devient review/feat-export ?"
    answers:
      - "Elle tourne jusqu'à ce qu'on l'arrête à la main"
      - "GitLab l'arrête"
      - "Elle devient la production"
    correct: 2
    explanation: "GitLab arrête l'environnement quand sa branche est fusionnée ou supprimée."
  - prompt: "Une branche est abandonnée sans être fusionnée ni supprimée. Qu'est-ce qui arrête sa review app ?"
    answers:
      - "Le délai auto_stop_in"
      - "resource_group"
      - "Rien ne peut l'arrêter"
    correct: 1
    explanation: "Passé le délai sans nouveau déploiement, l'environnement s'arrête."
  - prompt: "Deux déploiements vers le même environnement partent en même temps. Quel mot-clé les fait passer l'un après l'autre ?"
    answers:
      - "environment"
      - "auto_stop_in"
      - "resource_group"
    correct: 3
    explanation: "Un seul job d'un même resource_group tourne à la fois ; les autres attendent."
```

## Récap

- Une **review app** est la version d'une branche, déployée pour être essayée pendant la relecture.
- C'est un environnement **dynamique**, nommé d'après la branche, avec son **adresse**.
- Il s'arrête à la **fusion** ou à la suppression de la branche, par un job `on_stop`, ou après le délai `auto_stop_in`.
- Les environnements **oubliés** coûtent : l'arrêt automatique les évite.
- `resource_group` fait passer les déploiements **un à la fois**.
- Le pipeline peut aussi créer et détruire une vraie machine, avec Terraform et Ansible.

Quand démarre chaque job d'un pipeline : [Stages ou DAG : quand un job démarre](https://byte-layers.com/fr/bits/pipeline-dag).

> 📖 [Environnements](https://docs.gitlab.com/ci/environments/) · [Environnement dynamique](https://docs.gitlab.com/ci/environments/#create-a-dynamic-environment) · [Arrêt par défaut](https://docs.gitlab.com/ci/environments/#default-stopping-behavior) · [Arrêt après un délai](https://docs.gitlab.com/ci/environments/#stop-an-environment-after-a-certain-time-period) · [Review apps](https://docs.gitlab.com/ci/review_apps/) · [resource_group](https://docs.gitlab.com/ci/resource_groups/)

```ack
J'ai compris
```
