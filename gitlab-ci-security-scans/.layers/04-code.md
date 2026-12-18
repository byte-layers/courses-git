---
title: "04 - Scanner le code"
description: "Lancer un job Semgrep donné, glisser un eval sur une branche d'essai, et voir que Semgrep le trouve quand les scans de dépendances et de secrets ne voient rien."
---

Les scans des étapes 02 et 03 lisent les dépendances et cherchent des secrets. Aucun ne lit ce que fait votre code. Une **analyse statique de sécurité** (SAST) le lit sans l'exécuter, et cherche des constructions dangereuses : une requête SQL montée à la main, un `eval`, un chemin de fichier venu de l'utilisateur. Cette étape en lance une, Semgrep, et lui glisse un `eval`.

## 04.1 - Lancer Semgrep

<!-- goal: run -->

`atelier/pipelines/04-code.yml` reprend le pipeline de l'étape 03 et ajoute un job :

```yaml
semgrep:
  stage: scan
  needs: []
  image: semgrep/semgrep:1.184.0
  allow_failure: true
  script:
    - semgrep scan --config auto --error .
```

| Élément | Rôle |
|---|---|
| `semgrep scan .` | analyse les fichiers suivis par Git dans le dossier |
| `--config auto` | choisit des règles du registre de Semgrep selon les langages trouvés : JavaScript, JSON, YAML… |
| `--error` | sort avec le code 1 s'il trouve quelque chose ; sans cette option, Semgrep signale et réussit |

Copiez ce pipeline :

```exec
label: "Prendre le pipeline de l'étape 04"
---
cp atelier/pipelines/04-code.yml atelier/calculatrice/.gitlab-ci.yml
```

Publiez-le sur `main`, où le code ne contient aucune construction dangereuse :

```exec
label: "Publier le scan du code"
---
(cd atelier/calculatrice && git commit -am "Scanner le code" && git push)
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
grep -q '^semgrep:' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas semgrep : copiez atelier/pipelines/04-code.yml."; exit 1; }
echo "$OUT" | grep -q '^semgrep success ' || { echo "semgrep n'a pas réussi sur main : $(echo "$OUT" | grep '^semgrep'). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "Semgrep n'a rien trouvé dans le code de main."
```

## 04.2 - Glisser un eval sur une branche d'essai

<!-- goal: run, observe -->

🧪 **Expérience.** Une collègue propose une opération qui calcule une expression écrite en texte, comme `"2 * (3 + 4)"`. Elle l'écrit avec `eval`, qui exécute n'importe quel texte comme du JavaScript. Créez une branche d'essai :

```exec
label: "Créer la branche essai-code"
---
(cd atelier/calculatrice && git switch -c essai-code)
```

Ajoutez l'opération à la fin de `operations.js` :

| Morceau | Rôle |
|---|---|
| `cat >> atelier/calculatrice/operations.js` | ajoute à la fin du fichier ce que `cat` lit, sans effacer le reste |
| `<<'EOF'` … `EOF` | ce que `cat` lit : les lignes qui suivent, jusqu'à la ligne `EOF` |

```exec
label: "Ajouter l'opération evaluer"
---
cat >> atelier/calculatrice/operations.js <<'EOF'

function evaluer(expression) {
  return eval(expression);
}

module.exports.evaluer = evaluer;
EOF
```

Publiez la branche, sans merge request :

```exec
label: "Publier la branche essai-code"
---
(cd atelier/calculatrice && git commit -am "Évaluer une expression" && git push -u origin essai-code)
```

```quiz
prompt: "Avant de regarder : lesquels des quatre scans signalent l'eval ?"
answers:
  - "npm-audit et trivy-fs : eval est une fonction vulnérable de Node"
  - "Tous les quatre : chacun lit operations.js"
  - "semgrep seulement : les autres lisent les dépendances ou cherchent des secrets, pas ce que fait le code"
correct: 3
explanation: "npm audit et Trivy comparent des versions de paquets à une base ; gitleaks cherche des chaînes qui ressemblent à des secrets. Aucun ne lit la logique du code. Semgrep, lui, a une règle pour eval."
```

Quand le pipeline de la branche est fini, lisez le log de semgrep :

```exec
label: "Lire le log de semgrep sur la branche"
---
sh atelier/tools/pipeline.sh --log semgrep --branch essai-code
```

Le log donne la règle, le fichier et la ligne :

```text
    operations.js
    ❯❱ javascript.browser.security.eval-detected.eval-detected
          ❰❰ Blocking ❱❱
          Detected the use of eval(). eval() can be dangerous if used to evaluate dynamic content. …
           20┆ return eval(expression);
```

```verify
OUT=$(sh atelier/tools/pipeline.sh --branch essai-code) || exit 1
echo "$OUT" | grep -q '^semgrep failed ' || { echo "semgrep n'est pas en échec sur essai-code : $(echo "$OUT" | grep '^semgrep'). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^gitleaks success ' || { echo "gitleaks n'a pas réussi sur essai-code : $(echo "$OUT" | grep '^gitleaks'). La branche part-elle bien de main, sans config.js ?"; exit 1; }
echo "Semgrep a trouvé l'eval ; gitleaks n'a rien vu."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "evaluer n'est appelée qu'avec des expressions écrites par l'équipe dans les tests. Semgrep a-t-il tort de la signaler ?"
    answers:
      - "Oui : un scanner ne signale que du code exploitable"
      - "Non, mais c'est à l'équipe de juger : Semgrep voit un motif dangereux sans savoir d'où vient l'expression ; on corrige, ou on écarte ce résultat en le justifiant"
      - "Non : eval est interdit en JavaScript depuis Node 18"
    correct: 2
    explanation: "Un SAST lit le code sans l'exécuter : il signale des motifs, et produit des faux positifs. Le jour où evaluer recevra un texte venu d'un formulaire, elle exécutera n'importe quoi. Un résultat écarté se justifie, par exemple par un commentaire nosemgrep qui dit pourquoi."
```

Revenez sur `main` et supprimez la branche d'essai :

```exec
label: "Supprimer la branche essai-code"
---
(cd atelier/calculatrice && git switch main && git branch -D essai-code && git push origin --delete essai-code)
```

```verify
D=atelier/calculatrice
[ "$(git -C "$D" branch --show-current)" = main ] || { echo "Votre dépôt n'est pas sur main : git switch main, dans $D."; exit 1; }
git -C "$D" ls-remote --exit-code --heads origin essai-code >/dev/null 2>&1 && { echo "La branche essai-code existe encore sur GitLab : git push origin --delete essai-code, dans $D."; exit 1; }
grep -q 'eval' "$D/operations.js" && { echo "operations.js de main contient eval : l'opération a-t-elle été ajoutée sur main ?"; exit 1; }
echo "La branche d'essai est supprimée, main n'a pas d'eval."
```

⚖️ **Remarque.** GitLab fournit ses propres jobs d'analyse, à inclure : le modèle *Jobs/SAST* pour le code, *Jobs/Secret-Detection* pour les secrets, chacun par `include: - template:`. Ils s'appuient eux aussi sur Semgrep et gitleaks. Dans l'offre gratuite, leurs résultats sont dans un rapport JSON en artefact ; les offres payantes les affichent dans la merge request et le tableau de bord de sécurité. Écrire ses propres jobs, comme ici, montre ce que fait chaque outil et règle chaque seuil.
