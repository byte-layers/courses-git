---
title: "01 - Reprendre le projet"
description: "Repartir du projet ipconvert sur la branche develop, ou le recréer avec la page de rattrapage."
---

Cette étape est un **support** : elle remet le projet dans l'état attendu. Le premier geste objectif est à l'étape 02.

## 01.1 - Reprendre le projet

Si vous avez fait le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), placez-vous sur `develop` et récupérez la fusion faite sur GitLab :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git log --oneline -3
```

**Rattrapage**, si vous arrivez sans le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup) : la [page de rattrapage](https://github.com/byte-layers/courses-git/blob/main/stacks/gitlab-ci-python/RATTRAPAGE.md#lab-2) recrée le projet et `develop` ; elle s'ouvre dans un nouvel onglet : revenez ici ensuite.

Dans les deux cas, vous êtes maintenant sur `develop`, avec le même code que `main`.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/requirements.txt?ref=develop" >/dev/null 2>&1 || { echo "develop n'a pas requirements.txt sur GitLab : suivez la page de rattrapage, section Lab 2 (lien en 01.1)."; exit 1; }
B=$(cd ~/byte-layers/git/ci-python/ipconvert 2>/dev/null && git branch --show-current)
[ "$B" = "develop" ] || { echo "Votre clone n'est pas sur develop (branche actuelle : ${B:-aucun clone}) : git switch develop."; exit 1; }
echo "Le projet est prêt, votre clone est sur develop."
```
