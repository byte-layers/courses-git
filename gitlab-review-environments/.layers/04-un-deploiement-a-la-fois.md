---
title: "04 - Un seul déploiement à la fois"
description: "Voir deux déploiements de la même review app tourner en même temps, puis les mettre en file avec resource_group."
---

Un vrai déploiement dure : il copie des fichiers, redémarre un service, migre une base. Si deux commits arrivent coup sur coup sur la même branche, deux pipelines déploient le même environnement en même temps, et le plus lent écrase le plus récent. Cette étape le provoque, puis le corrige avec `resource_group`.

## 04.1 - Provoquer deux déploiements simultanés

<!-- goal: run, observe -->

🧪 **Expérience.** Elle se joue sur une nouvelle merge request, depuis une branche partie de `main` :

```exec
label: "Créer la branche puissance depuis main"
---
(cd atelier/calculatrice && git switch main && git pull && git switch -c puissance)
```

`atelier/pipelines/04-deux-deploiements.yml` reprend le pipeline de l'étape 03, nom de l'environnement compris, avec un arrêt automatique après une heure et une ligne de plus dans `deploy:review` : `sleep 90`, qui simule un déploiement d'une minute et demie. Prenez-le et publiez la branche en ouvrant sa merge request :

```exec
label: "Prendre le pipeline 04.1 et ouvrir la merge request"
---
cp atelier/pipelines/04-deux-deploiements.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Déploiement qui dure" && git push -u origin puissance -o merge_request.create -o merge_request.target=main -o merge_request.remove_source_branch)
```

Ouvrez **Build**, **Jobs**. Quand `deploy:review` de ce pipeline est **en cours** (*running*), poussez aussitôt un second commit :

```exec
label: "Pousser un second commit pendant le déploiement"
---
(cd atelier/calculatrice && git commit --allow-empty -m "Second commit pendant le déploiement" && git push)
```

```quiz
prompt: "Avant de regarder : le second pipeline arrive à deploy:review alors que le premier déploie encore. Que fait GitLab ?"
answers:
  - "Il lance le second déploiement : deux jobs déploient review/puissance en même temps"
  - "Il annule le premier déploiement, devenu inutile"
  - "Il fait attendre le second jusqu'à la fin du premier"
correct: 1
explanation: "Le premier deploy:review est interruptible: false : le nouveau pipeline ne l'annule pas. Rien ne dit non plus à GitLab que les deux jobs touchent la même chose : ils tournent ensemble."
```

Dans **Build**, **Jobs**, deux `deploy:review` sont *running* en même temps, sur le même environnement. Le terminal le montre aussi, pour le second pipeline :

```exec
label: "Afficher le dernier pipeline de merge request"
---
sh atelier/tools/pipeline.sh --mr
```

![Build > Jobs filtré sur Running : deux jobs deploy:review de la même merge request tournent en même temps, un par pipeline (projet de test calculatrice-review-r8b, décembre 2026)](assets/04-1-deux-deploiements.webp)

Ici, la page déployée en dernier gagne, quel que soit le commit. Sur un vrai serveur, deux déploiements simultanés peuvent laisser un mélange des deux versions.

```verify
OUT=$(sh atelier/tools/pipeline.sh --mr --mr-history) || exit 1
C=atelier/calculatrice
grep -q 'resource_group' $C/.gitlab-ci.yml && { echo "Le pipeline contient déjà resource_group : cette section se joue avec atelier/pipelines/04-deux-deploiements.yml."; exit 1; }
A=$(git -C $C log --format=%H --grep='^Déploiement qui dure$' -1); B=$(git -C $C log --format=%H --grep='^Second commit pendant le déploiement$' -1)
[ -n "$A" ] && [ -n "$B" ] || { echo "Les deux commits de la section manquent sur cette branche : publiez le pipeline 04.1, puis le second commit pendant le déploiement (blocs ci-dessus)."; exit 1; }
echo "$OUT" | grep -qE "^mr $A (canceled|failed)$" && { echo "Le pipeline du premier commit a été annulé ou a échoué : le second commit est sans doute parti avant que deploy:review tourne. Recommencez avec un commit vide : (cd atelier/calculatrice && git commit --allow-empty -m 'Déploiement qui dure' && git push), puis le second commit quand deploy:review est running."; exit 1; }
for H in $A $B; do echo "$OUT" | grep -qE "^mr $H (success|running)$" || { echo "Le commit ${H%"${H#???????}"} n'a pas de pipeline de merge request réussi ou en cours : $(echo "$OUT" | grep "^mr $H" || echo aucun). Relancez la vérification dans une minute."; exit 1; }; done
echo "Deux pipelines de review/puissance sont partis, sans file d'attente."
```

## 04.2 - Mettre les déploiements en file avec resource_group

<!-- goal: configure, observe -->

🧪 **Expérience.** Pour que deux déploiements d'une même branche passent l'un après l'autre, `atelier/pipelines/04-resource-group.yml` ajoute une seule ligne à `deploy:review` :

```yaml
  resource_group: review/$CI_COMMIT_REF_SLUG
```

Un **groupe de ressources** est un nom : deux jobs du projet qui portent le même ne tournent jamais en même temps. Le second attend que le premier ait fini, à l'état *waiting for resource*, affiché *Waiting*. Le nom reprend celui de l'environnement : deux branches différentes déploient toujours en parallèle, deux commits d'une même branche passent l'un après l'autre.

📖 [GitLab : Control the job concurrency](https://docs.gitlab.com/ci/resource_groups/)

Prenez ce pipeline, puis poussez deux commits de la même façon : le second quand `deploy:review` du premier est en cours.

```exec
label: "Prendre le pipeline 04.2 et le publier"
---
cp atelier/pipelines/04-resource-group.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Un déploiement à la fois" && git push)
```

Quand `deploy:review` de ce pipeline est en cours, poussez le second commit :

```exec
label: "Pousser un second commit pendant le déploiement"
---
(cd atelier/calculatrice && git commit --allow-empty -m "Second commit, en file" && git push)
```

Dans **Build**, **Jobs**, le second `deploy:review` affiche *Waiting* tant que le premier tourne, puis démarre ; le filtre **Status** de la liste l'appelle *Waiting for resource*.

![Build > Jobs filtré sur Waiting for resource : le deploy:review du second pipeline attend, à l'état Waiting, que celui du premier ait fini (projet de test calculatrice-review-r8b, décembre 2026)](assets/04-2-waiting-for-resource.webp)

```verify
OUT=$(sh atelier/tools/pipeline.sh --mr --mr-history) || exit 1
C=atelier/calculatrice
grep -qE '^  resource_group: review/\$CI_COMMIT_REF_SLUG *$' $C/.gitlab-ci.yml || { echo "deploy:review n'a pas de resource_group : copiez atelier/pipelines/04-resource-group.yml (bloc ci-dessus)."; exit 1; }
A=$(git -C $C log --format=%H --grep='^Un déploiement à la fois$' -1); B=$(git -C $C log --format=%H --grep='^Second commit, en file$' -1)
[ -n "$A" ] && [ -n "$B" ] || { echo "Les deux commits de la section manquent sur cette branche : publiez le pipeline 04.2, puis le second commit pendant le déploiement (blocs ci-dessus)."; exit 1; }
echo "$OUT" | grep -qE "^mr $A (canceled|failed)$" && { echo "Le pipeline du premier commit a été annulé ou a échoué : le second commit est sans doute parti avant que deploy:review tourne. Recommencez avec un commit vide : (cd atelier/calculatrice && git commit --allow-empty -m 'Un déploiement à la fois' && git push), puis le second commit quand deploy:review est running."; exit 1; }
for H in $A $B; do echo "$OUT" | grep -qE "^mr $H success$" || { echo "Le commit ${H%"${H#???????}"} n'a pas encore de pipeline de merge request vert : $(echo "$OUT" | grep "^mr $H" || echo aucun). Le second déploiement attend le premier ; relancez la vérification dans une minute ou deux."; exit 1; }; done
echo "resource_group est en place, et les deux pipelines de review/puissance sont verts."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pendant que le second deploy:review attend, une merge request de la branche division déploie. Attend-elle aussi ?"
    answers:
      - "Non : son groupe de ressources est review/division, un autre nom"
      - "Oui : un projet n'a qu'un groupe de ressources"
      - "Oui : resource_group bloque tous les jobs du stage review"
    correct: 1
    explanation: "Seuls les jobs qui portent le même nom de groupe s'attendent. Comme le nom reprend CI_COMMIT_REF_SLUG, chaque branche a sa file : les branches restent parallèles entre elles."
```

> ⚖️ Par défaut, la file sert les jobs dans un ordre quelconque (`unordered`). Le réglage `process_mode` du groupe, changé par l'API, impose `oldest_first` (le plus ancien pipeline d'abord) ou `newest_first` (le plus récent d'abord) ; avec ce dernier, le réglage *Prevent outdated deployment jobs* du projet empêche l'ancien déploiement, passé après, d'écraser le nouveau. 📖 [GitLab : Process modes](https://docs.gitlab.com/ci/resource_groups/#process-modes)
