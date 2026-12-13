---
title: "03 - Travailler sur develop et fusionner par une merge request"
description: "Créer la branche develop et y ajouter la conversion inverse, lire la protection de main et protéger develop avec une règle de branche, puis fusionner develop dans main par une merge request qui ferme l'issue #1."
---

Une équipe ne travaille pas directement sur `main` : elle prépare ses changements sur une autre branche, ici `develop`, et les fait entrer dans `main` par une **merge request** (MR), une demande de fusion que GitLab affiche, que l'on peut relire, et qui garde la trace de la décision. 03.1 à 03.3 sont des **objectifs** ; 03.4 est un **support**.

## 03.1 - Travailler sur develop

<!-- goal: create -->

Créez la branche `develop` et placez-vous dessus :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch -c develop
```

`git switch -c develop` crée la branche à partir de celle où vous êtes, `main`, et s'y place.

Ajoutez à `ipconvert.py` la fonction demandée par l'issue #1, `to_ipv4`, qui retrouve l'IPv4 d'une adresse mappée :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat >> ipconvert.py <<'EOF'


def to_ipv4(ipv6):
    """::ffff:192.168.1.10 -> 192.168.1.10"""
    return str(ipaddress.IPv6Address(ipv6).ipv4_mapped)
EOF
```

`cat >>` ajoute les lignes à la fin du fichier, sans effacer ce qui y est déjà, comme `>>` à l'étape 02.

Ajoutez son test à la fin de `test_ipconvert.py` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat >> test_ipconvert.py <<'EOF'


def test_to_ipv4():
    assert ipconvert.to_ipv4("::ffff:192.168.1.10") == "192.168.1.10"
EOF
```

Committez les deux fichiers et publiez la branche :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add . && git commit -m "Retrouve l'IPv4 d'une adresse mappée" && git push -u origin develop
```

`git push -u origin develop` publie la branche sur GitLab, et `-u` la lie à la branche distante : les prochains `git push` et `git pull` sur `develop` sauront où aller. GitLab répond avec un lien pour créer une merge request.

Dans GitLab, **Code > Branches** montre maintenant les deux branches :

```gallery
- src: assets/03-1-develop-branch.webp
  caption: "develop, publiée à côté de main"
```

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/branches/develop" >/dev/null 2>&1 || { echo "La branche develop n'est pas sur GitLab : relancez git push -u origin develop."; exit 1; }
curl -fsS "$A/repository/files/ipconvert.py/raw?ref=develop" 2>/dev/null | grep -q 'def to_ipv4' || { echo "ipconvert.py de develop n'a pas to_ipv4."; exit 1; }
echo "develop est publiée avec to_ipv4."
```

## 03.2 - Protéger main et develop

<!-- goal: configure, observe -->

Une **branche protégée** limite qui peut y pousser, qui peut y fusionner une merge request, et interdit de la supprimer par un `git push` ou de réécrire son historique (`git push --force`). Dans GitLab, ces protections se règlent par des **règles de branche**.

Ouvrez **Settings > Repository**, puis la section **Branch rules**. La branche `main` y est déjà, marquée **Default** et **Protected** : GitLab protège la branche par défaut de chaque nouveau projet. Cliquez sur **View details** et lisez ses deux réglages :

| Réglage | Valeur pour `main` | Ce qu'il permet |
|---|---|---|
| **Allowed to merge** | Maintainers | fusionner une merge request dans `main` |
| **Allowed to push and merge** | Maintainers | pousser directement sur `main`, et fusionner |

« Maintainers » veut dire : le rôle Maintainer et les rôles au-dessus. Vous êtes **Owner**, au-dessus de Maintainer : c'est pour cela que votre `git push` sur `main`, à l'étape 02, est passé. Un membre **Developer** de l'équipe, lui, serait refusé : il peut ouvrir une merge request, mais c'est un Maintainer ou un Owner qui la fusionne.

Protégez maintenant `develop`. Revenez à **Branch rules**, cliquez sur **Add branch rule**, puis **Branch name or pattern**, choisissez `develop` et validez avec **Create branch rule**. GitLab crée la règle avec les mêmes réglages que pour `main`.

`develop` ne pourra plus être supprimée par un `git push`, ni réécrite par un `git push --force`, et seuls les Maintainers et les rôles au-dessus pourront y pousser. Comme vous êtes Owner, vos `git push` sur `develop` continueront de passer dans les labs suivants.

Le parcours dans **Branch rules**, de `main` à la nouvelle règle de `develop` :

```gallery
- src: assets/03-2a-branch-rules-main.webp
  caption: "Settings > Repository > Branch rules : main, default et protected"
- src: assets/03-2b-main-details.webp
  caption: "View details : qui peut fusionner, qui peut pousser"
- src: assets/03-2c-add-branch-rule.webp
  caption: "Add branch rule, puis Branch name or pattern"
- src: assets/03-2d-create-rule-develop.webp
  caption: "develop choisie, puis Create branch rule"
- src: assets/03-2e-develop-rule-created.webp
  caption: "La règle de develop, avec les mêmes réglages que main"
- src: assets/03-2f-rules-main-develop.webp
  caption: "main et develop, toutes deux protégées"
```

📖 [GitLab : Protected branches, Protect a branch](https://docs.gitlab.com/user/project/repository/branches/protected/#protect-a-branch) · [Push and merge permissions](https://docs.gitlab.com/user/project/repository/branches/protected/#push-and-merge-permissions)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/branches/main" 2>/dev/null | grep -q '"protected":true' || { echo "main n'est pas protégée : ajoutez-lui une règle de branche."; exit 1; }
curl -fsS "$A/repository/branches/develop" 2>/dev/null | grep -q '"protected":true' || { echo "develop n'est pas protégée : Settings > Repository > Branch rules > Add branch rule."; exit 1; }
echo "main et develop sont protégées."
```

## 03.3 - Fusionner develop dans main par une merge request

<!-- goal: create, observe -->

Ouvrez **Code > Merge requests**, puis **Create merge request** (**New merge request** sur d'anciennes versions) :

1. **Source branch** : `develop`, la branche qui apporte les changements ; **Target branch** : `main`, celle qui les reçoit. Cliquez sur **Compare branches and continue**.
2. **Title** : `Retrouver l'IPv4 d'une adresse mappée`.
3. **Description** : `Closes #1`, ou le numéro de votre issue IPv4 s'il est différent. Ce mot-clé suivi d'un numéro fermera l'issue au moment où la merge request sera fusionnée dans `main`, la branche par défaut.
4. Dans **Merge options**, il n'y a pas de case **Delete source branch** : `develop` est protégée depuis 03.2, et GitLab ne supprime pas une branche source protégée.
5. Cliquez sur **Create merge request**.

Sur une branche de fonctionnalité, non protégée, la case **Delete source branch when merge request is accepted** apparaît, cochée par défaut : une telle branche se supprime d'ordinaire après la fusion. `develop`, elle, dure.

Parcourez l'onglet **Changes** : il montre les deux fichiers modifiés, ligne par ligne, comme le verrait un relecteur. Puis, dans l'onglet **Overview**, cliquez sur **Merge**.

Ouvrez enfin **Plan > Work items** et remplacez **Open** par **Closed** dans le filtre **State** : l'issue #1 y est passée. Ouvrez-la : elle cite la merge request qui l'a fermée.

Les captures suivent la merge request, de sa création à l'issue fermée :

```gallery
- src: assets/03-3a-mr-new.webp
  caption: "Code > Merge requests, puis Create merge request"
- src: assets/03-3b-mr-branches.webp
  caption: "develop vers main, puis Compare branches and continue"
- src: assets/03-3c-mr-title-description.webp
  caption: "Le titre, et Closes #1 : GitLab propose l'issue"
- src: assets/03-3d-mr-options-create.webp
  caption: "Merge options sans case de suppression, puis Create merge request"
- src: assets/03-3e-mr-created.webp
  caption: "La merge request ouverte : elle fermera #1"
- src: assets/03-3f-mr-changes.webp
  caption: "L'onglet Changes : les deux fichiers modifiés"
- src: assets/03-3g-mr-merge.webp
  caption: "Overview, puis Merge"
- src: assets/03-3h-mr-merged.webp
  caption: "Fusionnée : develop n'est pas supprimée, #1 est fermée"
- src: assets/03-3i-issue-closed.webp
  caption: "Work items, filtre Closed : l'issue #1"
- src: assets/03-3j-issue-closed-by-mr.webp
  caption: "L'issue #1 cite la merge request qui l'a fermée"
```

📖 [GitLab : Creating merge requests](https://docs.gitlab.com/user/project/merge_requests/creating_merge_requests/) · [Closing issues automatically](https://docs.gitlab.com/user/project/issues/managing_issues/#closing-issues-automatically)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/merge_requests?state=merged&source_branch=develop&target_branch=main" 2>/dev/null | grep -q '"iid"' || { echo "Aucune merge request de develop vers main n'est fusionnée."; exit 1; }
curl -fsS "$A/repository/files/ipconvert.py/raw?ref=main" 2>/dev/null | grep -q 'def to_ipv4' || { echo "main n'a pas encore to_ipv4."; exit 1; }
curl -fsS "$A/issues?in=title&search=IPv4&state=closed" 2>/dev/null | grep -q '"iid"' || { echo "L'issue IPv4 est encore ouverte : la description de la merge request contenait-elle Closes suivi de son numéro ?"; exit 1; }
curl -fsS "$A/repository/branches/develop" >/dev/null 2>&1 || { echo "develop a été supprimée à la fusion : republiez-la depuis votre clone (git switch develop && git push)."; exit 1; }
echo "develop est fusionnée dans main, l'issue IPv4 est fermée, et develop existe toujours."
```

> ⚖️ En tant que membre du projet avec les droits **Owner**, vous avez le droit de pousser sur `main`. Vous auriez donc pu fusionner en local, puis pousser `main` à jour ; ces commandes sont à lire, pas à lancer :
>
> ```bash
> git switch main
> git merge develop
> git push
> ```
>
> Si vous travaillez seulement en local, avec vos branches et sans merge request, les changements qui arrivent sur la branche principale ne suivent aucune règle particulière, et GitLab n'en garde que les commits : ni relecture, ni qui a accepté, ni lien avec l'issue. Une merge request, elle, se consulte : on y voit les changements, qui les a acceptés et quelle issue elle ferme. Elle peut aussi lancer les tests avec un **pipeline** avant le bouton **Merge** : c'est ce qu'ajoute le lab suivant.

## 03.4 - Mettre à jour le clone

Mettez votre clone à jour : la fusion a eu lieu sur GitLab, pas sur votre poste.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull
```

Revenez ensuite sur `develop`, la branche d'où repart le lab suivant :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop
```

## Récapitulatif

- Un **groupe** range les projets d'une équipe ; vous y êtes **Owner**, le rôle le plus élevé.
- Le README coché à la création donne un premier commit sur `main`, la branche **par défaut**.
- Une **issue** a un numéro ; `Closes #1` dans une merge request la ferme à la fusion dans la branche par défaut.
- `.gitignore` tient hors du dépôt ce qui n'a rien à y faire : environnement virtuel, caches, notes locales.
- Les **règles de branche** protègent `main` et `develop` : qui pousse, qui fusionne, et plus de suppression ni de `--force`.
- La **merge request** fusionne `develop` dans `main` en laissant une trace ; protégée, `develop` n'est pas supprimée à la fusion.

Gardez le projet et le clone : le lab [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline) en repart.
