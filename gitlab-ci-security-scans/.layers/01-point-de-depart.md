---
title: "01 - Ouvrir le lab et publier la calculatrice"
description: "Ouvrir le lab avec l'extension, copier le kit dans atelier/, créer un projet public vide sur gitlab.com, y publier la calculatrice et lire son pipeline de départ, sans aucun scan."
---

Cette étape prépare votre dossier de travail et votre projet, puis vous fait lire le pipeline auquel les étapes suivantes ajoutent les scans.

## 01.1 - Ouvrir le lab et copier le kit

Ouvrez ce lab avec l'extension byte_layers : le bouton **Ouvrir dans VSCode** de la page du lab, ou **Open a Course from Git** dans le panneau byte_layers. VS Code ouvre le dossier du lab : vous y trouvez ces étapes (`.layers/`) et le kit (`kit/`). Toutes les commandes partent de ce dossier, où s'ouvre le terminal de l'extension.

Le kit de départ est dans `kit/start`. Il contient :

| Dossier | Contenu |
|---|---|
| `calculatrice/` | le projet : le code Node.js, ses tests, le script de construction et le pipeline de départ |
| `correctif/` | le `package.json` et le `package-lock.json` d'une version corrigée, pour l'étape 05 |
| `pipelines/` | les versions successives du `.gitlab-ci.yml`, une par étape |
| `tools/` | `pipeline.sh`, qui affiche le dernier pipeline d'une branche, ses jobs, et le log d'un job |

Copiez-le dans `atelier/`, votre dossier de travail. Git l'ignore : une mise à jour du lab ne touchera pas à vos fichiers. Une seule fois : relancée, la copie créerait `atelier/start/`.

```exec
label: "Copier le kit dans atelier/"
---
cp -R kit/start atelier && ls atelier
```

```verify
[ -d atelier/pipelines ] && [ -f atelier/calculatrice/.gitlab-ci.yml ] && [ -f atelier/tools/pipeline.sh ] || { echo "atelier/ est absent ou incomplet : supprimez-le s'il existe, puis copiez le kit (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
echo "Le kit est dans atelier/."
```

## 01.2 - Publier la calculatrice sur un projet neuf

Sur gitlab.com, créez un projet **vide** : **New project**, **Create blank project**, nom `calculatrice-securite`, visibilité **Public**, et **décochez** *Initialize repository with a README*. Public, parce que `pipeline.sh` et les vérifications du lab lisent l'API de GitLab, qui montre les pipelines d'un projet public à tous.

**Facultatif, mais conseillé : un jeton de lecture.** Les vérifications du lab et `pipeline.sh` lisent l'API de GitLab. Sans connexion, gitlab.com n'accepte que 60 requêtes par heure depuis une même adresse IP, et ce lab peut en faire davantage. Un **jeton d'accès personnel** en lecture seule relève cette limite. Sur gitlab.com : votre avatar, **Edit profile**, **Personal access tokens**, **Generate token**, **Legacy token** ; un nom (`byte-layers-lab`), une expiration courte (une semaine), la seule portée **read_api**. Copiez le jeton `glpat-` affiché, puis rangez-le dans `atelier/.jeton-gitlab` ; la commande le lit au clavier sans l'afficher :

```bash
printf 'Jeton : '; stty -echo; read -r T; stty echo; echo; printf '%s' "$T" > atelier/.jeton-gitlab; chmod 600 atelier/.jeton-gitlab; unset T
```

| Morceau | Rôle |
|---|---|
| `stty -echo; read -r T; stty echo` | lit le jeton sans l'afficher, dans la variable `T` |
| `printf '%s' "$T" > atelier/.jeton-gitlab` | l'écrit dans le fichier, sans retour à la ligne ; `pipeline.sh` le lit s'il existe |
| `chmod 600` | rend le fichier lisible par vous seul |
| `unset T` | efface le jeton de la mémoire du terminal |

Sans jeton, le lab marche aussi, mais une vérification peut répondre que GitLab limite les requêtes : il faut alors attendre jusqu'à une heure.

⚖️ **Remarque.** Git ignore `atelier/`, et le jeton ne peut que lire, mais il lit tout ce que votre compte voit, projets privés compris. Il reste en clair sur votre disque jusqu'à son expiration : la fin du lab le supprime, et vous le révoquez sur gitlab.com.

Les commandes qui entrent dans un dossier sont entre parenthèses, comme `(cd atelier/calculatrice && git status)`. Les parenthèses lancent la commande dans un sous-shell : le terminal reste à la racine du lab, et la commande suivante part du même endroit.

Faites de `atelier/calculatrice` un dépôt Git, avec un premier commit :

```exec
label: "Créer le dépôt de la calculatrice"
---
(cd atelier/calculatrice && git init -b main && git add . && git commit -m "Point de départ")
```

Reliez-le à votre projet : sur la page du projet, le bouton **Code** donne son adresse, *Clone with SSH*. Remplacez l'adresse d'exemple par la vôtre :

```bash
(cd atelier/calculatrice && git remote add origin git@gitlab.com:demo-votre-nom/calculatrice-securite.git)
```

Envoyez la branche `main` : le `git push` lance le premier pipeline.

```exec
label: "Envoyer main"
---
(cd atelier/calculatrice && git push -u origin main)
```

```verify
git -C atelier/calculatrice rev-parse -q --verify origin/main >/dev/null || { echo "main n'est pas encore sur GitLab : reliez le dépôt à votre projet (git remote add), puis envoyez main, depuis le dossier du lab."; exit 1; }
echo "main est sur GitLab : le premier pipeline tourne."
```

## 01.3 - Lire le pipeline de départ

<!-- goal: run, observe -->

Le pipeline de départ, dans `atelier/calculatrice/.gitlab-ci.yml`, a quatre stages :

| Stage | Jobs | Ce qu'ils font |
|---|---|---|
| `build` | `build-app` | `npm run build`, qui produit `dist/`, gardé en artefact |
| `test` | `lint`, `unit-tests`, `integration-tests` | la syntaxe des fichiers, les tests `mocha`, et un appel d'opération suivi d'une attente de 60 secondes, comme une suite d'intégration plus longue |
| `package` | `package` | une archive de `dist/` |
| `livraison` | `livrer` | une livraison simulée, à lancer à la main sur `main` |

Les jobs Node étendent le modèle `.npm`, rangé dans `ci/npm.yml` et inclus par `include: local:` : `npm ci --ignore-scripts` avec un cache npm ; `--ignore-scripts` empêche les paquets d'exécuter leurs propres scripts d'installation. `npm ci` installe les versions exactes de `package-lock.json`, dont lodash 4.17.4. `workflow:rules` lance un seul pipeline par commit, `needs` fait partir les jobs sans attendre leur stage. Aucun job ne cherche de faille : c'est l'objet des étapes suivantes.

Ouvrez **Build**, **Pipelines** : le pipeline passe au vert en deux ou trois minutes, `livrer` restant `manual`, en attente d'un clic. Le terminal donne le même état :

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

La première ligne donne le numéro et l'état du pipeline, la deuxième sa durée une fois qu'il est fini, les suivantes chaque job, son état et sa durée. Un job encore `pending` ou `running` : relancez la commande un peu plus tard.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute. En échec ? Ouvrez Build > Pipelines et lisez le log du job en rouge."; exit 1; }
echo "$OUT" | grep -q '^unit-tests success ' || { echo "Le dernier pipeline de main n'a pas de unit-tests réussi : le pipeline est-il bien celui du kit ?"; exit 1; }
echo "La calculatrice est publiée, son pipeline est vert, sans aucun scan."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Le pipeline est vert. Qu'est-ce que cela dit de la sécurité de la calculatrice ?"
    answers:
      - "Elle est sûre : npm ci refuse d'installer un paquet vulnérable"
      - "Rien : aucun job ne cherche de faille, il prouve seulement que le code se construit et que ses tests passent"
      - "Elle est sûre : GitLab bloque les pipelines qui utilisent des paquets vulnérables"
    correct: 2
    explanation: "Un pipeline ne vérifie que ce que ses jobs vérifient. npm ci installe les versions du lockfile sans les juger, et GitLab ne cherche rien de lui-même. La vieille lodash passe inaperçue tant qu'aucun scanner ne la regarde."
```
