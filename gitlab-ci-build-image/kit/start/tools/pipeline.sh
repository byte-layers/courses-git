#!/bin/sh
# Affiche le dernier pipeline de main du projet cloné dans atelier/calculatrice,
# puis ses jobs : « pipeline <id> <statut> », puis « <job> <statut> » par ligne.
# Lit l'API de GitLab sans connexion : le projet doit être public. Sans connexion, gitlab.com
# accepte 60 requêtes par heure et par adresse IP ; avec un jeton d'accès personnel (portée
# read_api) dans le fichier atelier/.jeton-gitlab ou la variable GITLAB_TOKEN, la limite est bien plus haute.
R=$(git -C atelier/calculatrice remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/calculatrice n'a pas de remote origin : refaites 01.2, depuis le dossier du lab." >&2; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
[ -z "$GITLAB_TOKEN" ] && [ -s atelier/.jeton-gitlab ] && GITLAB_TOKEN=$(cat atelier/.jeton-gitlab)
# Le jeton ne part qu'en HTTPS, et vers un hôte nommé gitlab
case "$H" in https://gitlab.*|https://*.gitlab.*) ;; *) GITLAB_TOKEN="" ;; esac
get() { if [ -n "$GITLAB_TOKEN" ]; then curl -fsS -H "Authorization: Bearer $GITLAB_TOKEN" "$1"; else curl -fsS "$1"; fi; }
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
if [ -n "$GITLAB_TOKEN" ]; then C=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $GITLAB_TOKEN" "$A"); else C=$(curl -s -o /dev/null -w '%{http_code}' "$A"); fi
[ "$C" = 429 ] && { echo "GitLab limite les requêtes (429 ; sans jeton, 60 par heure et par adresse IP) : réessayez un peu plus tard." >&2; exit 1; }
[ "$C" = 401 ] && { echo "GitLab refuse le jeton (401) : il a expiré ou il est mal copié ; recréez-le, ou supprimez atelier/.jeton-gitlab pour continuer sans." >&2; exit 1; }
[ "$C" = 200 ] || { echo "Le projet n'est pas visible sans connexion (code $C) : Settings > General > Visibility, passez-le en Public." >&2; exit 1; }
L=$(get "$A/pipelines?ref=main&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur main : le git push a-t-il réussi ?" >&2; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
echo "pipeline $ID $(echo "$L" | sed -E 's/^[^]]*"status":"([a-z_]+)".*/\1/')"
get "$A/pipelines/$ID/jobs?per_page=100" 2>/dev/null | tr '{' '\n' | sed -nE 's/.*"status":"([a-z_]+)".*"name":"([^"]+)".*/\2 \1/p'
[ "$1" = "--tags" ] && get "$A/registry/repositories?tags=true" 2>/dev/null | tr '{' '\n' | sed -nE 's/.*"name":"([0-9a-f]{40})".*/tag \1/p'
exit 0
