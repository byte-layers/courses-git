---
title: "05 - Fusionner dans main"
description: "Fusionner develop dans main par une merge request qui affiche le pipeline et ferme l'issue des tests, puis voir le pipeline tourner sur main."
---

Le pipeline est prêt sur `develop`. Il reste à l'amener sur `main`, la branche par défaut, par une merge request. 05.1 est un **objectif**.

## 05.1 - Fusionner develop dans main

<!-- goal: run, observe -->

Ouvrez **Code > Merge requests**, puis **Create merge request** (**New merge request** sur d'anciennes versions de GitLab) :

1. **Source branch** `develop`, **Target branch** `main`, puis **Compare branches and continue**.
2. **Title** : `Tester automatiquement à chaque push`.
3. **Description** : `Closes #2`, ou le numéro de votre issue « Tester automatiquement à chaque push ».
4. Si la case **Delete source branch when merge request is accepted** apparaît, décochez-la : `develop` doit durer. Elle n'apparaît pas si `develop` est protégée, comme au lab précédent.
5. **Create merge request**.

La page de la merge request affiche un encadré de pipeline : celui du dernier commit de `develop`, avec son statut. Un relecteur sait, avant de fusionner, que les tests passent. Cliquez sur **Merge**.

Ouvrez **Build > Pipelines** : la fusion a créé un commit sur `main`, et donc un nouveau pipeline, sur `main` cette fois, avec ses trois stages et sa propre archive.

📖 [GitLab : Creating merge requests](https://docs.gitlab.com/user/project/merge_requests/creating_merge_requests/) · [Closing issues automatically](https://docs.gitlab.com/user/project/issues/managing_issues/#closing-issues-automatically)

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=main" 2>/dev/null | grep -q 'package-job' || { echo "main n'a pas encore le pipeline avec package-job : la merge request est-elle fusionnée ?"; exit 1; }
curl -fsS "$A/issues?in=title&search=push&state=closed" 2>/dev/null | grep -q '"iid"' || { echo "L'issue « Tester automatiquement à chaque push » est encore ouverte : la description contenait-elle Closes suivi de son numéro ?"; exit 1; }
S=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "main a son pipeline vert, et l'issue des tests est fermée." ;;
  failed) echo "Le pipeline de main a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le pipeline de main est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

Mettez votre clone à jour : `main` reçoit la fusion, puis vous revenez sur `develop`, où le lab suivant reprend.

```exec
label: "Mettre le clone à jour"
---
(cd atelier/ipconvert && git switch main && git pull && git switch develop && git pull)
```

## Récapitulatif

- `.gitlab-ci.yml`, à la racine, décrit le pipeline : des **jobs** rangés dans des **stages**, lancés à chaque push.
- Un job dit son `stage`, son `image` et son `script` ; la première commande qui échoue fait échouer le job, et le **log** dit pourquoi.
- Chaque job part d'un **conteneur neuf** : ce qu'un job crée disparaît, sauf ce qu'on transmet.
- Le **cache** transmet `.venv/` au job suivant pour aller plus vite, sans garantie.
- L'**artefact** garde un résultat, l'archive, téléchargeable jusqu'à `expire_in` ; il n'est produit que si les stages d'avant ont réussi.
- La merge request affiche le pipeline avant le bouton **Merge**.

Le lab [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag) repart de ce pipeline.
