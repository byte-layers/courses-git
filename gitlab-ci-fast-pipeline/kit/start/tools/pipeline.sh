#!/bin/sh
# Affiche les pipelines du projet cloné dans atelier/calculatrice.
#   sans option   : le dernier pipeline de main, sa durée une fois fini, puis chaque job, dans l'ordre
#                   de création, son état et sa durée :
#                   « pipeline <id> <état> », « durée <n> s », puis « <job> <état> <n> s »
#   --mr          : la même chose pour le dernier pipeline de merge request
#   --commit      : tous les pipelines du commit où en est votre dépôt local,
#                   « pipeline <id> <source> <état> » par ligne (push : pipeline de branche,
#                   merge_request_event : pipeline de merge request)
#   --history     : les cinq derniers pipelines de main, « main <id> <état> », du plus récent au plus ancien
#   --log <job>   : les lignes du log de <job>, dans le dernier pipeline de main, qui parlent du cache
#                   et de npm ci
# Lit l'API de GitLab avec un jeton d'accès personnel (portée read_api), dans le fichier
# atelier/.jeton-gitlab ou la variable GITLAB_TOKEN : GitLab le demande pour donner le log d'un job.
R=$(git -C atelier/calculatrice remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/calculatrice n'a pas de remote origin : refaites 01.2, depuis le dossier du lab." >&2; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
[ -z "$GITLAB_TOKEN" ] && [ -s atelier/.jeton-gitlab ] && GITLAB_TOKEN=$(cat atelier/.jeton-gitlab)
# Le jeton ne part qu'en HTTPS, et vers un hôte nommé gitlab
case "$H" in https://gitlab.*|https://*.gitlab.*) ;; *) GITLAB_TOKEN="" ;; esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
get() {
  if [ -n "$GITLAB_TOKEN" ]; then O=$(curl -sS -w '\n%{http_code}' -H "Authorization: Bearer $GITLAB_TOKEN" "$1"); else O=$(curl -sS -w '\n%{http_code}' "$1"); fi
  C=$(printf '%s\n' "$O" | tail -1); B=$(printf '%s\n' "$O" | sed '$d')
  case "$C" in
    200) printf '%s\n' "$B" ;;
    429) echo "GitLab limite les requêtes (429 ; sans jeton, 60 par heure et par adresse IP) : réessayez un peu plus tard." >&2; exit 1 ;;
    401) if [ -n "$GITLAB_TOKEN" ]; then echo "GitLab refuse le jeton (401) : il a expiré ou il est mal copié ; recréez-le (01.2)." >&2; else echo "GitLab demande un jeton pour cette lecture (401) : créez-le (01.2)." >&2; fi; exit 1 ;;
    403|404) echo "Le projet n'est pas visible sans connexion (code $C) : vérifiez l'adresse du remote, puis Settings > General > Visibility, passez-le en Public." >&2; exit 1 ;;
    *) echo "L'API de GitLab a répondu $C." >&2; exit 1 ;;
  esac
}
split() { sed -E 's/(^\[|,)\{"id":/\n/g'; }
show() {  # $1 : requête qui choisit le pipeline, $2 : message si aucun
  L=$(get "$A/pipelines?$1&per_page=1") || exit 1
  ID=$(echo "$L" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
  [ -n "$ID" ] || { echo "Aucun pipeline $2" >&2; exit 1; }
  D=$(get "$A/pipelines/$ID") || exit 1
  echo "pipeline $ID $(echo "$D" | sed -E 's/^[^]]*"status":"([a-z_]+)".*/\1/')"
  echo "$D" | sed -nE 's/.*"duration":([0-9]+).*/durée \1 s/p'
  get "$A/pipelines/$ID/jobs?per_page=100" | split | sed -nE -e 's/^[0-9]+,"status":"([a-z_]+)","stage":"[^"]*","name":"([^"]+)".*"duration":([0-9]+)[.0-9]*,.*/\2 \1 \3 s/p' -e 't' -e 's/^[0-9]+,"status":"([a-z_]+)","stage":"[^"]*","name":"([^"]+)".*/\2 \1 - s/p' | awk '{ l[NR] = $0 } END { for (i = NR; i > 0; i--) print l[i] }'
}
case "$1" in
  "") show "ref=main" "sur main : le git push a-t-il réussi ?" ;;
  --mr) show "source=merge_request_event" "de merge request : la merge request est-elle ouverte ?" ;;
  --commit)
    S=$(git -C atelier/calculatrice rev-parse HEAD)
    get "$A/pipelines?sha=$S&per_page=20" | split | sed -nE 's/^([0-9]+),.*"status":"([a-z_]+)","source":"([a-z_]+)".*/pipeline \1 \3 \2/p' ;;
  --history)
    get "$A/pipelines?ref=main&per_page=5" | split | sed -nE 's/^([0-9]+),.*"status":"([a-z_]+)".*/main \1 \2/p' ;;
  --log)
    [ -n "$2" ] || { echo "Donnez le nom du job : --log unit-tests" >&2; exit 1; }
    L=$(get "$A/pipelines?ref=main&per_page=1") || exit 1
    ID=$(echo "$L" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
    J=$(get "$A/pipelines/$ID/jobs?per_page=100" | split | sed -nE "s/^([0-9]+),\"status\":\"[a-z_]+\",\"stage\":\"[^\"]*\",\"name\":\"$2\".*/\1/p")
    [ -n "$J" ] || { echo "Le dernier pipeline de main n'a pas de job $2." >&2; exit 1; }
    echo "job $2 ($J), pipeline $ID"
    O=$(get "$A/jobs/$J/trace") || exit 1
    printf '%s\n' "$O" | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g; s/^[0-9]{4}-[0-9-]+T[0-9:.]+Z [0-9]{2}[OE]\+? ?//; s/section_(start|end):[0-9]+:[a-z_0-9.]+//g' | grep -vE '^ *$|presigned URL|Selecting primary cache URL|Downloading cache from|Uploading cache.zip' | grep -iE 'cache|npm ci|added [0-9]+ packages' ;;
  *) echo "Option inconnue : $1" >&2; exit 1 ;;
esac
exit 0
