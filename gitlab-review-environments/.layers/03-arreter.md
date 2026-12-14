---
title: "03 - Arrêter l'environnement de trois façons"
description: "Relier un job d'arrêt à l'environnement avec on_stop, l'arrêter par un bouton, lui donner un délai d'arrêt automatique, puis le voir s'arrêter seul à la fusion."
---

Une review app oubliée continue de tourner : sur un vrai serveur, elle coûte de la mémoire, une adresse, parfois une base de données. Cette étape apprend à l'environnement à s'arrêter : d'abord par un bouton, puis après un délai, enfin quand la merge request est fusionnée.

## 03.1 - Arrêter l'environnement par le bouton Stop

<!-- goal: run, observe -->

🧪 **Expérience.** L'encart de la merge request montre déjà un bouton d'arrêt, un carré. Pour l'instant, il ne ferait que marquer `review/division` comme arrêté : aucun job ne démonterait ce qui tourne. `atelier/pipelines/03-stop.yml` reprend le pipeline de l'étape 02, nom de l'environnement compris, et ajoute un job d'arrêt :

```yaml
deploy:review:
  # … inchangé, sauf :
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    url: https://$CI_PROJECT_ROOT_NAMESPACE.gitlab.io/-/$CI_PROJECT_NAME/-/jobs/$CI_JOB_ID/artifacts/public/index.html
    on_stop: stop:review

stop:review:
  stage: review
  needs: []
  variables:
    GIT_STRATEGY: none
  script:
    - echo "Arrêt de la review app review/$CI_COMMIT_REF_SLUG"
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    action: stop
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      when: manual
      allow_failure: true
```

| Élément | Rôle |
|---|---|
| `on_stop: stop:review` | dans `deploy:review` : le job que GitLab lance quand on arrête cet environnement |
| `environment: action: stop` | `stop:review` arrête l'environnement de ce nom au lieu de le déployer |
| `GIT_STRATEGY: none` | le job n'a besoin d'aucun fichier du dépôt : il ne le clone pas, et démarre plus vite |
| `when: manual` | le job ne part pas seul dans le pipeline : il attend un clic, ou l'arrêt de l'environnement |
| `allow_failure: true` | le pipeline est vert même si ce job manuel n'a jamais été lancé |

Ici, le script n'a rien à démonter : la page vit dans les artefacts. Sur un vrai serveur, c'est lui qui supprime le conteneur ou la base de la review app ; vous l'écrirez à l'étape 05.

Prenez ce pipeline et publiez-le sur la branche `division`, dont la merge request est ouverte :

```exec
label: "Prendre le pipeline 03.1 et le publier"
---
cp atelier/pipelines/03-stop.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Un job pour arrêter la review app" && git push)
```

Quand le pipeline est fini, ouvrez **Operate**, **Environments** : la ligne `review/division` a un bouton **Stop** (un carré), qui lance maintenant `stop:review`.

```quiz
prompt: "Avant de cliquer : que se passe-t-il quand vous cliquez sur Stop ?"
answers:
  - "GitLab lance le job stop:review du dernier déploiement, puis marque l'environnement arrêté"
  - "GitLab supprime l'environnement et son historique"
  - "GitLab relance deploy:review"
correct: 1
explanation: "Stop lance le job désigné par on_stop. L'environnement passe par stopping pendant le job, puis stopped. Il reste dans la liste, onglet Stopped, avec son historique : un nouveau déploiement le rendra available."
```

Cliquez sur **Stop**, puis confirmez.

Quand l'environnement a quitté l'onglet **Active** pour **Stopped**, lisez l'état depuis le terminal :

```exec
label: "Afficher le pipeline et les environnements"
---
sh atelier/tools/pipeline.sh --mr --envs
```

`stop:review` est passé de `manual` à `success`, et `review/division` est `stopped`. L'adresse de la page répond encore : l'artefact vit jusqu'à son `expire_in`. Arrêter un environnement lance le job d'arrêt ; c'est à ce job de démonter ce qui tourne.

```verify
OUT=$(sh atelier/tools/pipeline.sh --mr --envs) || exit 1
grep -q 'on_stop: stop:review' atelier/calculatrice/.gitlab-ci.yml || { echo "deploy:review n'a pas de on_stop : copiez atelier/pipelines/03-stop.yml (bloc ci-dessus)."; exit 1; }
echo "$OUT" | grep -q '^stop:review success$' || { echo "stop:review n'a pas tourné dans le dernier pipeline de merge request : le pipeline est-il fini ? Cliquez sur Stop dans Operate > Environments."; exit 1; }
echo "$OUT" | grep -q '^env review/division stopped$' || { echo "review/division n'est pas encore arrêté : relancez la vérification dans quelques secondes."; exit 1; }
echo "Le bouton Stop a lancé stop:review et arrêté l'environnement."
```

## 03.2 - Programmer l'arrêt après un délai

<!-- goal: configure, observe -->

🧪 **Expérience.** Une review app dont la merge request n'avance plus reste déployée tant que personne ne l'arrête à la main. Pour qu'elle s'arrête seule, `atelier/pipelines/03-auto-stop.yml` ajoute à l'environnement un délai d'arrêt :

```yaml
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    url: https://$CI_PROJECT_ROOT_NAMESPACE.gitlab.io/-/$CI_PROJECT_NAME/-/jobs/$CI_JOB_ID/artifacts/public/index.html
    on_stop: stop:review
    auto_stop_in: ____  # dix minutes, dans la syntaxe des durées de GitLab
```

`auto_stop_in` compte à partir du dernier déploiement : passé ce délai, GitLab arrête l'environnement comme le bouton Stop, en lançant `stop:review`. Chaque nouveau déploiement repart de zéro. Sur gitlab.com, la tâche qui arrête les environnements expirés ne passe qu'**une fois par heure** : l'arrêt a lieu au premier passage après l'échéance, pas à la minute près.

Copiez ce fichier à la place de `atelier/calculatrice/.gitlab-ci.yml`, puis remplacez-y `____` par un délai de dix minutes, écrit comme GitLab l'attend.

```exec
label: "Prendre le pipeline 03.2"
---
cp atelier/pipelines/03-auto-stop.yml atelier/calculatrice/.gitlab-ci.yml
```

📖 [GitLab : environment:auto_stop_in](https://docs.gitlab.com/ci/yaml/#environmentauto_stop_in)

```hint
C'est la même syntaxe que `expire_in` dans les artefacts du pipeline : un nombre, une espace, puis l'unité en anglais.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
    auto_stop_in: 10 minutes
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q 'auto_stop_in' "$F" || { echo "Le pipeline n'a pas de auto_stop_in : copiez atelier/pipelines/03-auto-stop.yml (bloc ci-dessus)."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F : remplacez-le par le délai."; exit 1; }
grep -qE "^    auto_stop_in: [\"']?10 ?(min|mins|minute|minutes)[\"']? *(#.*)?$" "$F" || { echo "Le délai n'est pas de dix minutes, écrit comme 10 minutes : $(grep 'auto_stop_in' "$F" | sed 's/^ *//')."; exit 1; }
echo "L'environnement s'arrêtera dix minutes après son dernier déploiement."
```

Publiez-le : le pipeline redéploie `review/division`, qui redevient `available`, avec un compte à rebours.

```exec
label: "Publier le délai d'arrêt"
---
(cd atelier/calculatrice && git commit -am "La review app s'arrête après dix minutes" && git push)
```

Dans **Operate**, **Environments**, la ligne `review/division` affiche *Auto stop in 10 minutes*, sous ses boutons, une fois le déploiement fini. Le terminal donne l'heure prévue :

```exec
label: "Afficher les environnements et leur arrêt prévu"
---
sh atelier/tools/pipeline.sh --mr --envs
```

La ligne de `review/division` se termine par *arrêt prévu le …*, dix minutes après la fin de `deploy:review`, en heure UTC. Inutile d'attendre : la section suivante arrête l'environnement autrement.

![Operate > Environments, onglet Active : l'environnement de review avec son dernier déploiement, les boutons Open et Stop (carré rouge), et la mention Auto stop in 59 minutes ; ici review/puissance, déployé à l'étape 04 avec un délai d'une heure (projet de test calculatrice-review-r8b, décembre 2026)](assets/03-environnement-stop-auto-stop.webp)

```verify
OUT=$(sh atelier/tools/pipeline.sh --mr --envs) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de merge request n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^env review/division available arrêt prévu le ' || { echo "review/division n'a pas d'arrêt prévu : $(echo "$OUT" | grep '^env review/division'). Le pipeline avec auto_stop_in est-il publié et fini ?"; exit 1; }
echo "L'environnement a un arrêt prévu, dix minutes après son déploiement."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Un nouveau commit arrive sur division neuf minutes après le déploiement. Quand l'environnement s'arrêtera-t-il ?"
    answers:
      - "Dix minutes après la fin du nouveau déploiement, au passage suivant de la tâche horaire"
      - "Une minute plus tard : le délai court depuis le premier déploiement"
      - "Jamais : un second déploiement annule auto_stop_in"
    correct: 1
    explanation: "Chaque déploiement réussi recalcule l'échéance à partir de son auto_stop_in. Une branche active garde sa review app ; une branche oubliée la perd au premier passage de la tâche après l'échéance."
```

## 03.3 - Voir l'environnement s'arrêter à la fusion

<!-- goal: run, observe -->

🧪 **Expérience.** Le cas le plus courant : la merge request est fusionnée, la review app n'a plus de raison d'être. `review/division` est `available` depuis 03.2 ; s'il est déjà arrêté, un commit vide le redéploie :

```bash
(cd atelier/calculatrice && git commit --allow-empty -m "Redéployer avant la fusion" && git push)
```

```quiz
prompt: "Avant de regarder : review/division est available, son arrêt est prévu dans plusieurs minutes. Que devient-il quand vous fusionnez la merge request ?"
answers:
  - "Il s'arrête aussitôt : GitLab lance son job d'arrêt"
  - "Il reste available jusqu'à son arrêt prévu"
  - "Il est redéployé pour main"
correct: 1
explanation: "Avec des pipelines de merge request, GitLab arrête l'environnement quand la merge request est fusionnée ou fermée, et aussi quand sa branche est supprimée : il lance le job on_stop du dernier déploiement, sans attendre auto_stop_in."
```

Ouvrez la merge request de `division` et cliquez sur **Merge**. La case *Delete source branch* est cochée : l'option de push `merge_request.remove_source_branch` l'a cochée à la création.

```exec
label: "Afficher les environnements"
---
sh atelier/tools/pipeline.sh --mr --envs
```

Quelques secondes après la fusion, `review/division` passe par `stopping`, pendant que `stop:review` tourne, puis `stopped`.

```verify
OUT=$(sh atelier/tools/pipeline.sh --envs) || exit 1
(cd atelier/calculatrice && git fetch -q --prune origin) && (cd atelier/calculatrice && git branch -r | grep -q 'origin/division$') && { echo "La branche division existe encore sur GitLab : la merge request est-elle fusionnée, avec Delete source branch ?"; exit 1; }
echo "$OUT" | grep -q '^env review/division stopped$' || { echo "review/division est $(echo "$OUT" | sed -n 's#^env review/division ##p') : relancez la vérification dans quelques secondes."; exit 1; }
echo "La fusion a supprimé la branche et arrêté sa review app."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Une merge request reste ouverte trois semaines, sans commit ni relecture. Qu'est-ce qui arrête sa review app ?"
    answers:
      - "Son auto_stop_in : l'échéance passe, la tâche horaire lance stop:review"
      - "Rien tant que la merge request est ouverte"
      - "La fusion d'une autre merge request dans main"
    correct: 1
    explanation: "Fusion, fermeture et suppression de la branche arrêtent l'environnement, mais une merge request oubliée ne déclenche rien de tout cela. auto_stop_in est le filet de sécurité : la review app ne coûte que tant qu'on s'en sert."
```
