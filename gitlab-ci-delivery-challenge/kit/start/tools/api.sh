#!/bin/sh
# Lit l'API de GitLab pour le projet cloné dans atelier/calculatrice, avec votre jeton.
#   sh atelier/tools/api.sh <chemin>     affiche la réponse JSON de /projects/<projet>/<chemin>
#   sh atelier/tools/api.sh              affiche le projet lui-même
# Le jeton (portée read_api) est lu dans atelier/.jeton-gitlab, jamais affiché.
[ -d atelier/calculatrice/.git ] || { echo "atelier/calculatrice n'est pas un dépôt Git : refaites la tâche 1, depuis le dossier du challenge." >&2; exit 1; }
R=$(git -C atelier/calculatrice remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/calculatrice n'a pas de remote origin : refaites la tâche 1, depuis le dossier du challenge." >&2; exit 1; }
[ -s atelier/.jeton-gitlab ] || { echo "Il n'y a pas de jeton dans atelier/.jeton-gitlab : créez-le (Avant de commencer)." >&2; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
case "$H" in https://gitlab.*|https://*.gitlab.*) ;; *) echo "Le remote origin pointe vers $H, pas vers GitLab : le jeton ne part pas ailleurs que sur GitLab." >&2; exit 1 ;; esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
[ -n "$1" ] && A="$A/$1"
T=$(mktemp); trap 'rm -f "$T"' EXIT
C=$(curl -s -o "$T" -w '%{http_code}' -H "Authorization: Bearer $(cat atelier/.jeton-gitlab)" "$A")
case "$C" in
  200) cat "$T"; echo ;;
  401) echo "GitLab refuse le jeton (401) : il a expiré ou il est mal copié ; recréez atelier/.jeton-gitlab." >&2; exit 1 ;;
  403) echo "Le jeton n'a pas le droit de lire ce projet (403) : il lui faut la portée read_api." >&2; exit 1 ;;
  404) echo "GitLab ne trouve pas $1 (404) : le remote origin pointe-t-il vers votre projet ?" >&2; exit 1 ;;
  429) echo "GitLab limite les requêtes (429) : réessayez dans une minute." >&2; exit 1 ;;
  *) echo "GitLab répond $C à $A." >&2; exit 1 ;;
esac
