---
title: "03 - Des jobs qui partent sans attendre leur stage"
description: "Faire partir lint et unit-tests dès le début du pipeline avec needs, comparer la durée avant et après, puis voir un pipeline devenu inutile s'annuler grâce à interruptible."
---

Dans le pipeline de départ, `lint` et `unit-tests` attendent `build-app`, alors qu'ils n'ont pas besoin de `dist/` : ils lisent seulement le code. Cette étape leur dit de quoi ils ont vraiment besoin, puis apprend au pipeline à s'arrêter quand un commit plus récent le rend inutile.

## 03.1 - Déclarer ce dont chaque job a besoin

<!-- goal: configure -->

`needs` donne la liste des jobs qu'un job attend. Avec `needs`, un job n'attend plus tout le stage précédent : il part dès que les jobs de sa liste sont finis. `atelier/pipelines/03-needs.yml` reprend le pipeline de l'étape 02, `workflow` rempli, et ajoute :

```yaml
default:
  image: node:24-bookworm-slim
  interruptible: true

lint:
  stage: test
  needs: ____  # la valeur qui fait partir le job dès le début du pipeline
  # … script inchangé

unit-tests:
  stage: test
  needs: ____  # la même valeur
  # … script et rules inchangés

integration-tests:
  stage: test
  needs: [build-app]
  # … script inchangé

package:
  stage: package
  needs: [build-app, unit-tests]
  # … script inchangé
```

| Élément | Rôle |
|---|---|
| `needs: [build-app]` | `integration-tests` appelle le code construit, dans `dist/` : il attend `build-app`, et lui seul |
| `needs: [build-app, unit-tests]` | `package` emballe `dist/`, et seulement si les tests passent ; il n'attend plus `lint` ni `integration-tests` |
| `interruptible: true`, sous `default` | chaque job accepte d'être annulé quand un pipeline plus récent démarre sur la même branche |

Copiez ce pipeline à la place de celui de la calculatrice :

```exec
label: "Prendre le pipeline de l'étape 03"
---
cp atelier/pipelines/03-needs.yml atelier/calculatrice/.gitlab-ci.yml
```

Il reste deux blancs, `____`, de même valeur : celle qui fait partir `lint` et `unit-tests` dès le début du pipeline, parce qu'ils n'attendent aucun job. Ouvrez `atelier/calculatrice/.gitlab-ci.yml` et remplacez les deux `____`.

📖 [GitLab : CI/CD YAML syntax reference, needs](https://docs.gitlab.com/ci/yaml/#needs)

```hint
`needs` prend une liste de jobs. La liste des jobs que `lint` attend ne contient aucun job.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
lint:
  stage: test
  needs: []

unit-tests:
  stage: test
  needs: []
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q 'needs: \[build-app, unit-tests\]' "$F" || { echo "$F n'est pas le pipeline de l'étape 03 : copiez atelier/pipelines/03-needs.yml (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F."; exit 1; }
[ "$(grep -cE '^  needs: \[ *\] *(#.*)?$' "$F")" -eq 2 ] || { echo "lint et unit-tests attendent encore un job, ou l'un des deux seulement est changé : la valeur de needs est une liste, et elle ne doit citer aucun job."; exit 1; }
echo "lint et unit-tests n'attendent plus aucun job."
```

Publiez-le sur `main`, qui n'a pas de merge request ouverte : un pipeline de branche démarre.

```exec
label: "Publier needs sur main"
---
(cd atelier/calculatrice && git commit -am "Des jobs qui partent tôt" && git push)
```

```quiz
prompt: "Avant de regarder : dans ce pipeline, quels jobs démarrent dès le début ?"
answers:
  - "build-app seulement : c'est le premier stage"
  - "build-app, lint et unit-tests"
  - "Tous les jobs du stage test, integration-tests compris"
correct: 2
explanation: "build-app n'attend rien, comme tout job du premier stage. lint et unit-tests ont needs: [] : ils n'attendent rien non plus. integration-tests attend build-app, qu'il a dans sa liste."
```

Ouvrez le pipeline dans **Build**, **Pipelines** : lint et unit-tests tournent en même temps que build-app. Choisissez **Group jobs by** : **Job dependencies**, puis activez **Show dependencies** : des traits relient chaque job à ceux qu'il attend.

![Le pipeline groupé par Job dependencies : build-app, lint et unit-tests dans la première colonne, integration-tests et package reliés à ceux qu'ils attendent, livrer à part, manuel (projet de test calculatrice-rapide-r5, décembre 2026)](assets/03-1-needs-graphe.webp)

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
grep -q 'needs: \[\]' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas needs: [] : refaites 03.1."; exit 1; }
echo "Le pipeline avec needs est vert, $(echo "$OUT" | sed -n 2p)."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Comparez la durée de ce pipeline avec celle du pipeline de 02.3. Qu'est-ce qui fixe surtout la durée qui reste ?"
    answers:
      - "La chaîne build-app puis integration-tests, la plus longue, avec ses 60 secondes d'attente"
      - "lint, qui tourne maintenant plus longtemps"
      - "Le nombre de jobs : un pipeline dure la somme de ses jobs"
    correct: 1
    explanation: "Les jobs qui n'attendent rien tournent en parallèle de build-app. La durée du pipeline devient celle de son plus long chemin : build-app, integration-tests et ses 60 secondes, puis rien d'autre, livrer étant manuel. needs ne raccourcit aucun job ; il supprime des attentes."
  - prompt: "unit-tests échoue. Que devient package ?"
    answers:
      - "Il démarre quand même : il est dans un autre stage"
      - "Il ne démarre pas : il a unit-tests dans ses needs"
      - "Il démarre dès que build-app est fini, et l'échec de unit-tests est ignoré"
    correct: 2
    explanation: "Un job ne part que si les jobs de sa liste needs ont réussi. package attend build-app et unit-tests : l'échec de l'un suffit à le bloquer, quel que soit le stage."
```

## 03.2 - Annuler un pipeline devenu inutile

<!-- goal: run, observe -->

🧪 **Expérience.** Vous poussez un commit, puis, avant que son pipeline soit fini, un second. Le premier pipeline teste un code que plus personne ne livrera. Sur gitlab.com, l'option **Auto-cancel redundant pipelines** d'un projet est active par défaut (**Settings**, **CI/CD**, **General pipelines**) : un nouveau pipeline sur une branche annule les plus anciens de cette branche, sauf si l'un d'eux a déjà démarré un job qui refuse l'annulation, un job sans `interruptible: true`.

```quiz
prompt: "Avant de regarder : vous poussez deux commits à quelques secondes d'écart sur main. Que devient le premier pipeline ?"
answers:
  - "Il va jusqu'au bout, comme le second"
  - "Il échoue : deux pipelines ne peuvent pas tourner sur la même branche"
  - "Il est annulé : ses jobs sont interruptibles et un pipeline plus récent tourne sur main"
correct: 3
explanation: "Le second pipeline rend le premier redondant. Comme tous ses jobs ont interruptible: true, hérité de default, GitLab peut l'annuler, et l'annule."
```

Deux commits vides suffisent : `--allow-empty` crée un commit sans changement de fichier.

```exec
label: "Pousser deux commits coup sur coup"
---
(cd atelier/calculatrice && git commit --allow-empty -m "Premier envoi" && git push && git commit --allow-empty -m "Second envoi" && git push)
```

Quand les deux push sont finis, listez les derniers pipelines de `main` :

```exec
label: "Afficher les derniers pipelines de main"
---
sh atelier/tools/pipeline.sh --history
```

Les lignes vont du plus récent au plus ancien. Le pipeline du second envoi tourne ou a réussi, celui du premier est `canceled`. Dans **Build**, **Pipelines**, il porte l'étiquette *canceled*.

```verify
OUT=$(sh atelier/tools/pipeline.sh --history) || exit 1
S1=$(echo "$OUT" | sed -n 1p | awk '{print $3}'); S2=$(echo "$OUT" | sed -n 2p | awk '{print $3}')
[ "$S2" = canceled ] || { echo "L'avant-dernier pipeline de main est $S2, pas canceled. Le second push est-il parti avant la fin du premier pipeline ? Sinon, relancez le bloc des deux envois."; exit 1; }
case "$S1" in success|running|pending|created) ;; *) echo "Le dernier pipeline de main est $S1."; exit 1 ;; esac
echo "Le premier pipeline a été annulé par le second ($S1)."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Un job deploy-production, en cours, n'a pas interruptible: true. Un nouveau commit arrive sur main. Que fait l'annulation automatique ?"
    answers:
      - "Elle annule deploy-production au milieu de son travail"
      - "Elle n'annule pas le pipeline : un job en cours qui n'accepte pas l'annulation le protège"
      - "Elle met deploy-production en pause jusqu'à la fin du nouveau pipeline"
    correct: 2
    explanation: "Par défaut, GitLab n'annule un pipeline en cours que si ses jobs en cours sont interruptibles. Un déploiement arrêté au milieu laisserait la production dans un état inconnu : c'est pour lui qu'on garde interruptible: false."
```

⚖️ **Remarque.** `interruptible: true` sous `default` vaut pour tous les jobs. Un job qui ne doit jamais s'arrêter au milieu, comme un déploiement, le redéfinit à `false` pour lui seul. Le réglage **Auto-cancel redundant pipelines** se règle aussi dans le fichier, par `workflow:auto_cancel`.
