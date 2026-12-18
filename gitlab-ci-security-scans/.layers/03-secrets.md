---
title: "03 - Scanner les secrets"
description: "Lancer un job gitleaks donné sur tout l'historique Git, glisser un faux secret sur une branche d'essai, voir le job le trouver, puis le trouver encore après la suppression du fichier."
---

Une clé d'API, un mot de passe ou un jeton écrit dans le code part dans le dépôt, et avec lui chez tous ceux qui le clonent. Un **scan de secrets** cherche dans les fichiers ce qui ressemble à un secret : un format connu (une clé AWS, un jeton GitLab) ou une longue chaîne au hasard rangée dans une variable au nom parlant. Cette étape en lance un, puis le met à l'épreuve sur une branche d'essai.

## 03.1 - Lancer gitleaks sur tout l'historique

<!-- goal: run -->

`atelier/pipelines/03-secrets.yml` reprend le pipeline de l'étape 02 et ajoute un job :

```yaml
gitleaks:
  stage: scan
  needs: []
  image:
    name: zricethezav/gitleaks:v8.30.1
    entrypoint: [""]
  allow_failure: true
  variables:
    GIT_DEPTH: 0
  script:
    - gitleaks git --redact --verbose .
```

| Élément | Rôle |
|---|---|
| `gitleaks git .` | parcourt chaque commit de l'historique du dépôt, pas seulement les fichiers d'aujourd'hui |
| `GIT_DEPTH: 0` | par défaut, GitLab ne clone que les derniers commits ; `0` clone tout l'historique, que gitleaks doit lire |
| `--redact` | masque le secret trouvé dans le log : le log d'un job est lisible par tous ceux qui voient le projet, ici le monde entier |
| `--verbose` | affiche chaque découverte : la règle, le fichier, la ligne, le commit |

Copiez ce pipeline et publiez-le sur `main` :

```exec
label: "Prendre le pipeline de l'étape 03"
---
cp atelier/pipelines/03-secrets.yml atelier/calculatrice/.gitlab-ci.yml
```

`main` ne contient aucun secret : gitleaks doit y réussir.

```exec
label: "Publier le scan des secrets"
---
(cd atelier/calculatrice && git commit -am "Scanner les secrets" && git push)
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
grep -q '^gitleaks:' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas gitleaks : copiez atelier/pipelines/03-secrets.yml."; exit 1; }
echo "$OUT" | grep -q '^gitleaks success ' || { echo "gitleaks n'a pas réussi sur main : $(echo "$OUT" | grep '^gitleaks'). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "gitleaks a parcouru l'historique de main sans rien trouver."
```

## 03.2 - Glisser un faux secret sur une branche d'essai

<!-- goal: run, observe -->

🧪 **Expérience.** Créez une branche d'essai :

```exec
label: "Créer la branche essai-secret"
---
(cd atelier/calculatrice && git switch -c essai-secret)
```

Écrivez un fichier `config.js` qui range une fausse clé d'API, tirée au hasard, dans une constante :

| Morceau | Rôle |
|---|---|
| `head -c 48 /dev/urandom` | 48 octets au hasard |
| `base64 \| tr -dc 'A-Za-z0-9' \| cut -c1-32` | les change en texte, ne garde que lettres et chiffres, puis les 32 premiers |
| `K=$(…)` | range le résultat dans la variable `K` |
| `printf '…%s…' "$K" > …/config.js` | écrit le fichier, la clé à la place de `%s` |

```exec
label: "Écrire une fausse clé dans config.js"
---
K=$(head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-32) && printf '// Clé du service de taux de change\nconst API_KEY = "%s";\nmodule.exports = { API_KEY };\n' "$K" > atelier/calculatrice/config.js && cat atelier/calculatrice/config.js
```

Cette clé n'ouvre rien : elle a seulement la forme d'une vraie. Publiez la branche, sans merge request : un pipeline de branche la scanne.

```exec
label: "Publier la branche essai-secret"
---
(cd atelier/calculatrice && git add config.js && git commit -m "Clé du service de taux" && git push -u origin essai-secret)
```

```quiz
prompt: "Avant de regarder : gitleaks reconnaît-il cette clé, qui ne ressemble à aucun format de fournisseur connu ?"
answers:
  - "Non : gitleaks ne reconnaît que les formats des fournisseurs, comme les clés AWS ou les jetons GitLab"
  - "Oui : une longue chaîne au hasard, rangée dans une variable dont le nom contient KEY, ressemble à un secret"
  - "Non : le fichier n'est pas encore sur main"
correct: 2
explanation: "En plus des formats connus, gitleaks a une règle générique, generic-api-key : un nom de variable parlant (key, token, secret, password…) suivi d'une valeur dont l'entropie, la part de hasard, est élevée. Et il scanne la branche poussée, pas seulement main."
```

Quand le pipeline de la branche est fini, lisez le log de gitleaks :

```exec
label: "Lire le log de gitleaks sur la branche"
---
sh atelier/tools/pipeline.sh --log gitleaks --branch essai-secret
```

Le log donne une découverte, la clé masquée par `--redact` :

```text
Finding:     const API_KEY = "REDACTED"
Secret:      REDACTED
RuleID:      generic-api-key
Entropy:     4.687500
File:        config.js
Line:        2
```

suivie de `leaks found: 1`. Chez vous, l'entropie diffère : la clé est tirée au hasard. Le job est en échec, en orange : `allow_failure` laisse passer le pipeline.

```verify
OUT=$(sh atelier/tools/pipeline.sh --branch essai-secret) || exit 1
echo "$OUT" | grep -q '^gitleaks failed ' || { echo "gitleaks n'est pas en échec sur essai-secret : $(echo "$OUT" | grep '^gitleaks'). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "gitleaks a trouvé la fausse clé de essai-secret."
```

🧪 **Expérience.** Vous vous rendez compte de l'erreur, et vous supprimez le fichier dans un nouveau commit :

```exec
label: "Supprimer config.js et publier"
---
(cd atelier/calculatrice && git rm -q config.js && git commit -m "Retirer la clé" && git push)
```

```quiz
prompt: "Avant de regarder : config.js n'existe plus sur la branche. Que fait gitleaks dans le nouveau pipeline ?"
answers:
  - "Il échoue encore : la clé est toujours dans le commit précédent, et gitleaks lit tout l'historique"
  - "Il réussit : le fichier qui contenait la clé a disparu"
  - "Il ne tourne pas : un commit qui supprime un fichier ne lance pas de pipeline"
correct: 1
explanation: "Supprimer un fichier crée un nouveau commit ; l'ancien, avec la clé, reste dans l'historique, et chez quiconque a cloné ou récupéré la branche. gitleaks le lit : il échoue tant que ce commit existe."
```

```verify
[ -f atelier/calculatrice/config.js ] && { echo "config.js est encore là : lancez le bloc qui le supprime."; exit 1; }
[ "$(git -C atelier/calculatrice rev-parse HEAD)" = "$(git -C atelier/calculatrice rev-parse @{u} 2>/dev/null)" ] || { echo "Le commit qui supprime config.js n'est pas publié : relancez le bloc qui le supprime et le pousse."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh --branch essai-secret) || exit 1
echo "$OUT" | head -1 | grep -qE ' (success|failed)$' || { echo "Le pipeline de essai-secret tourne encore : relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^gitleaks failed ' || { echo "gitleaks n'est pas en échec dans le dernier pipeline de essai-secret : $(echo "$OUT" | grep '^gitleaks')."; exit 1; }
echo "La clé n'est plus dans les fichiers, mais gitleaks la trouve encore dans l'historique."
```

## 03.3 - Ranger la branche d'essai

Revenez sur `main` et supprimez la branche d'essai, sur votre poste et sur GitLab :

```exec
label: "Supprimer la branche essai-secret"
---
(cd atelier/calculatrice && git switch main && git branch -D essai-secret && git push origin --delete essai-secret)
```

```verify
D=atelier/calculatrice
[ "$(git -C "$D" branch --show-current)" = main ] || { echo "Votre dépôt n'est pas sur main : git switch main, dans $D."; exit 1; }
git -C "$D" ls-remote --exit-code --heads origin essai-secret >/dev/null 2>&1 && { echo "La branche essai-secret existe encore sur GitLab : git push origin --delete essai-secret, dans $D."; exit 1; }
echo "La branche d'essai est supprimée."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Ce n'était pas un essai : une vraie clé d'API a été poussée sur une branche d'un projet public, puis la branche supprimée. Que reste-t-il à faire ?"
    answers:
      - "Rien : la branche supprimée, la clé a disparu"
      - "Révoquer la clé chez le service qui l'a émise et en créer une nouvelle : elle a pu être copiée avant la suppression"
      - "Réécrire l'historique avec git filter-repo, et c'est réglé"
    correct: 2
    explanation: "Entre le push et la suppression, n'importe qui a pu cloner le projet, et des robots surveillent les dépôts publics justement pour ça. Effacer la clé de l'historique ne la rend pas secrète à nouveau : seule la révocation la rend inutile."
```

⚖️ **Remarque.** Un secret se scanne au mieux **avant** le push : gitleaks tourne aussi en crochet `pre-commit` sur le poste, et GitLab propose, dans son offre Ultimate, une *secret push protection* qui refuse le push d'un format de secret connu. Le scan du pipeline reste le filet : il voit tout ce qui est arrivé sur le serveur, y compris par des postes sans crochet.
