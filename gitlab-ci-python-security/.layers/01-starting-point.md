---
title: "01 - Une dépendance ancienne dans le projet"
description: "Ouvrir la branche feat/security et sa merge request, lire les familles de contrôles et ce que chacune trouve, retirer le faux scan, puis ajouter flask==2.2.0 à requirements.txt pour simuler une dépendance restée ancienne."
---

Cette étape remet le projet dans l'état attendu et y place ce que les contrôles devront trouver. 01.1, 01.2 et 01.3 sont des **supports** : le premier geste objectif est à l'étape 02.

## 01.1 - Ouvrir la branche et sa merge request

Partez de `develop` à jour et créez `feat/security` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git switch -c feat/security && git push -u origin feat/security
```

**Rattrapage**, si vous arrivez sans le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) : jouez le rattrapage de la première étape du lab [Créer son premier pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), puis ce bloc, qui pose sur `develop` le pipeline obtenu à la fin de [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse), tiré du dépôt public du cours, avant de lancer la commande ci-dessus.

```bash
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && mkdir -p .gitlab/ci
B=https://raw.githubusercontent.com/byte-layers/courses-git/main/gitlab-ci-python-cache-reuse/kit/solutions/04
curl -fsSL "$B/.gitlab-ci.yml" -o .gitlab-ci.yml
curl -fsSL "$B/.gitlab/ci/test.yml" -o .gitlab/ci/test.yml
echo 'FROM python:3.13-slim' > Dockerfile
git add . && git commit -m "Pipeline : cache et factorisation" && git push
```

Ouvrez une merge request de `feat/security` vers **`develop`**, titre `Contrôles de sécurité`.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
M=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null)
echo "$M" | grep -q '"iid"' || { echo "Aucune merge request ouverte depuis feat/security."; exit 1; }
echo "$M" | grep -q '"target_branch":"develop"' || { echo "La merge request de feat/security doit viser develop."; exit 1; }
echo "feat/security a sa merge request ouverte vers develop."
```

## 01.2 - Quatre familles, quatre questions

Un contrôle de sécurité dans un pipeline répond à une question précise, et ne voit rien en dehors :

| Famille | La question | Ce qu'elle lit | Outils de ce lab |
|---|---|---|---|
| **SCA**, analyse des dépendances | une bibliothèque que j'installe a-t-elle une faille connue ? | `requirements.txt`, comparé à des bases de failles publiées (CVE, avis) | pip-audit, Trivy, OSV-Scanner |
| **SAST**, analyse du code | mon code contient-il un motif dangereux ? | les fichiers source, sans les exécuter | Semgrep |
| **Secrets** | un mot de passe ou une clé est-il dans le dépôt, même effacé depuis ? | les fichiers et tout l'historique Git | Gitleaks |
| **Intégrité** | ce que le job installe est-il exactement ce qui a été vérifié ? | les hashes des paquets, le digest des images | pip, Docker |

Les jobs de ce lab vont dans le stage `scan`, qui existe déjà, et prennent la place de `fake-scan`. Retirez ce faux scan de `.gitlab-ci.yml` : supprimez le job `fake-scan` en entier, jusqu'à la ligne vide qui le suit.

```acknowledge
J'ai lu les quatre familles et retiré le job fake-scan
```

## 01.3 - Une dépendance restée ancienne

Pour que les contrôles aient quelque chose à trouver, ajoutez au projet une version ancienne de Flask, une bibliothèque web très répandue. `ipconvert` ne s'en sert pas : elle tient le rôle de la dépendance qu'un projet réel a ajoutée il y a trois ans et que personne n'a mise à jour.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo 'flask==2.2.0' >> requirements.txt && cat requirements.txt && git commit -am "Ajoute flask 2.2.0, une dépendance ancienne" && git push
```

| Morceau | Rôle |
|---|---|
| `echo 'flask==2.2.0' >> requirements.txt` | `>>` ajoute la ligne à la fin du fichier, sans effacer `pytest==9.0.3` |
| `cat requirements.txt` | affiche le fichier, pour vérifier ses deux lignes |
| `git commit -am …` | enregistre `requirements.txt` et le retrait de `fake-scan`, déjà suivis par Git |

`requirements.txt` a changé : la clé du cache aussi, et `build-app` installe Flask et ses dépendances dans un nouveau `.venv/`.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
R=$(curl -fsS "$A/repository/files/requirements.txt/raw?ref=feat%2Fsecurity" 2>/dev/null) || { echo "Pas de requirements.txt sur feat/security."; exit 1; }
echo "$R" | grep -qx 'flask==2.2.0' || { echo "requirements.txt de feat/security n'a pas la ligne flask==2.2.0."; exit 1; }
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null | grep -q '^fake-scan:' && { echo "Le job fake-scan est encore dans .gitlab-ci.yml."; exit 1; }
echo "flask 2.2.0 est une dépendance du projet."
```
