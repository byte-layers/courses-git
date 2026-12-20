#!/bin/sh
# Affiche le dernier pipeline du projet cloné dans atelier/calculatrice, puis ses jobs :
# « pipeline <id> <statut> », puis « <job> <statut> » par ligne.
#   sans option : le dernier pipeline de main
#   --mr        : le dernier pipeline de merge request
#   --mr-history : en plus, les vingt derniers pipelines de merge request, « mr <commit> <statut> »
#   --envs      : en plus, les environnements, « env <nom> <état> » par ligne, suivi de
#                 l'heure d'arrêt prévue quand l'environnement a un auto_stop_in
# Lit l'API de GitLab avec un jeton d'accès personnel (portée read_api), dans le fichier
# atelier/.jeton-gitlab ou la variable GITLAB_TOKEN : GitLab le demande pour lister les environnements.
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
[ "$C" = 401 ] && { echo "GitLab refuse le jeton (401) : il a expiré ou il est mal copié ; recréez-le (01.2)." >&2; exit 1; }
[ "$C" = 200 ] || { echo "Le projet n'est pas visible sans connexion (code $C) : Settings > General > Visibility, passez-le en Public." >&2; exit 1; }
Q="ref=main"; W="sur main : le git push a-t-il réussi ?"
for o in "$@"; do [ "$o" = "--mr" ] && { Q="source=merge_request_event"; W="de merge request : la merge request est-elle ouverte ?"; }; done
L=$(get "$A/pipelines?$Q&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline $W" >&2; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
echo "pipeline $ID $(echo "$L" | sed -E 's/^[^]]*"status":"([a-z_]+)".*/\1/')"
get "$A/pipelines/$ID/jobs?per_page=100" 2>/dev/null | tr '{' '\n' | sed -nE 's/.*"status":"([a-z_]+)".*"name":"([^"]+)".*/\2 \1/p'
for o in "$@"; do [ "$o" = "--mr-history" ] && get "$A/pipelines?source=merge_request_event&per_page=20" 2>/dev/null | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/.*"sha":"([0-9a-f]{40})".*"status":"([a-z_]+)".*/mr \1 \2/p' | awk 1; done
for o in "$@"; do [ "$o" = "--envs" ] || continue
  E=$(get "$A/environments?per_page=100" 2>/dev/null) || { [ -n "$GITLAB_TOKEN" ] && echo "GitLab ne donne pas les environnements : le jeton a-t-il la portée read_api ?" >&2 || echo "GitLab demande un jeton pour cette lecture (401) : créez-le (01.2)." >&2; exit 1; }
  printf '%s\n' "$E" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/^[0-9]+,"name":"([^"]+)".*"state":"([a-z]+)".*"auto_stop_at":"?([0-9T:-]{16}|null).*/env \1 \2 \3/p' | sed -E 's/ null$//; s/ ([0-9-]+)T([0-9:]+)$/ arrêt prévu le \1 à \2 UTC/' | awk 1; done
exit 0
