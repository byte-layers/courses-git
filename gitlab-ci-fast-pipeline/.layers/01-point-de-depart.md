---
title: "01 - Ouvrir le lab et publier le pipeline lent"
description: "Ouvrir le lab avec l'extension, copier le kit dans atelier/, créer un projet public vide sur gitlab.com, y publier la calculatrice et lire son pipeline de départ."
---

Cette étape prépare votre dossier de travail et votre projet, puis vous fait lire le pipeline que les étapes suivantes vont accélérer.

## 01.1 - Ouvrir le lab et copier le kit

Ouvrez ce lab avec l'extension byte_layers : le bouton **Ouvrir dans VSCode** de la page du lab, ou **Open a Course from Git** dans le panneau byte_layers. VS Code ouvre le dossier du lab : vous y trouvez ces étapes (`.layers/`) et le kit (`kit/`). Toutes les commandes partent de ce dossier, où s'ouvre le terminal de l'extension.

Le kit de départ est dans `kit/start`. Il contient :

| Dossier | Contenu |
|---|---|
| `calculatrice/` | le projet : le code Node.js, ses tests, le script de construction et le pipeline de départ |
| `pipelines/` | les versions successives du `.gitlab-ci.yml`, une ou plusieurs par étape |
| `tools/` | `pipeline.sh`, qui affiche les pipelines de votre projet, leurs jobs et leurs durées |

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

Sur gitlab.com, créez un projet **vide** : **New project**, **Create blank project**, nom `calculatrice-rapide`, visibilité **Public**, et **décochez** *Initialize repository with a README*. Public, parce que `pipeline.sh` et les vérifications du lab lisent l'API de GitLab, qui montre les pipelines d'un projet public à tous.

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
(cd atelier/calculatrice && git remote add origin git@gitlab.com:demo-votre-nom/calculatrice-rapide.git)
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
| `build` | `build-app` | `npm ci`, puis `npm run build`, qui produit `dist/`, gardé en artefact |
| `test` | `lint`, `unit-tests`, `integration-tests` | chacun refait `npm ci`, puis vérifie la syntaxe, lance les tests `mocha`, ou appelle une opération et attend 60 secondes, comme une suite d'intégration plus longue |
| `package` | `package` | une archive de `dist/` |
| `livraison` | `livrer` | une livraison simulée, à lancer à la main sur `main` |

Chaque job Node commence par `npm ci` : un job démarre dans un conteneur neuf, sans les paquets installés par le job d'avant. `--ignore-scripts` empêche les paquets d'exécuter leurs propres scripts d'installation. `unit-tests` est le seul job qui a des `rules`, et l'une d'elles parle des merge requests.

Ouvrez **Build**, **Pipelines**, puis le pipeline : les stages s'enchaînent de gauche à droite, chacun attendant que le précédent soit fini. Le terminal donne le même état, avec la durée de chaque job :

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

La première ligne donne le numéro et l'état du pipeline, la deuxième sa durée une fois qu'il est fini, les suivantes chaque job, son état et sa durée. Un job encore `pending` ou `running` : relancez la commande un peu plus tard. Le pipeline passe au vert en un peu plus de deux minutes, `livrer` restant `manual`, en attente d'un clic.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute. En échec ? Ouvrez Build > Pipelines et lisez le log du job en rouge."; exit 1; }
echo "$OUT" | grep -q '^integration-tests success ' || { echo "Le dernier pipeline de main n'a pas de integration-tests réussi : le pipeline est-il bien celui du kit ?"; exit 1; }
echo "Le pipeline de départ est vert, $(echo "$OUT" | sed -n 2p) : notez-la."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Dans ce pipeline, quand unit-tests démarre-t-il ?"
    answers:
      - "Dès le début du pipeline, parce qu'il n'a pas besoin de dist/"
      - "Quand build-app est fini, parce que unit-tests est dans le stage test, après build"
      - "Après integration-tests, parce que les jobs d'un stage s'exécutent l'un après l'autre"
    correct: 2
    explanation: "Sans needs, un job attend que tous les jobs du stage précédent soient finis. Les jobs d'un même stage, eux, tournent en même temps : lint, unit-tests et integration-tests partent ensemble, une fois build-app fini."
  - prompt: "Pourquoi chaque job Node commence-t-il par npm ci ?"
    answers:
      - "npm ci vérifie la syntaxe du code avant les tests"
      - "GitLab efface node_modules/ entre deux stages pour gagner de la place"
      - "Chaque job démarre dans un conteneur neuf : les paquets installés par build-app n'y sont pas"
    correct: 3
    explanation: "Un job ne voit que le dépôt cloné, plus les artefacts et le cache qu'on lui donne. Ici, il n'a ni l'un ni l'autre pour node_modules/ : il réinstalle tout depuis le registre npm. L'étape 04 lui donne un cache."
```
