#!/bin/sh
# Contrôle 03 : le registre du projet a l'image du dernier commit de main, et chaque image du pipeline est épinglée
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
echo "$Y" | grep -qE 'docker:[^[:space:]]*dind' && { echo "ÉCHEC : le .gitlab-ci.yml de main sur GitLab lance Docker in Docker (dind), qu'exclut le cahier des charges. Corrigez-le, puis poussez main."; exit 1; }
# Les images des jobs et des services ; une valeur $VARIABLE est résolue dans les variables du fichier
I=$(echo "$Y" | awk '
  function ind(l) { match(l, /^[[:space:]]*/); return RLENGTH }
  function out(v) { gsub(/["'\'']/, "", v); sub(/[[:space:]]+$/, "", v); if (v != "") print v }
  blk && ind($0) <= bi && $0 !~ /^[[:space:]]*$/ { blk=0 }
  blk && /^[[:space:]]*name:/ { v=$0; sub(/^[[:space:]]*name:[[:space:]]*/, "", v); out(v); blk=0; next }
  svc && /^[[:space:]]*-/ {
    if (li < 0) li=ind($0)
    if (ind($0) == li) { v=$0; sub(/^[[:space:]]*-[[:space:]]*/, "", v); if (v ~ /^name:/) sub(/^name:[[:space:]]*/, "", v); if (v !~ /^[a-z_]+:/ && v !~ /^\{/) out(v); else if (v ~ /^\{/) { sub(/.*name:[[:space:]]*/, "", v); sub(/[,}].*/, "", v); out(v) } }
    next }
  svc && $0 !~ /^[[:space:]]*$/ && ind($0) <= si { svc=0 }
  svc && /^[[:space:]]*name:/ && li >= 0 && ind($0) == li + 2 { v=$0; sub(/^[[:space:]]*name:[[:space:]]*/, "", v); out(v); next }
  svc { next }
  /^[[:space:]]*services:[[:space:]]*\[/ { v=$0; sub(/^[^[]*\[/, "", v); sub(/\].*/, "", v); n=split(v, a, ","); for (k=1;k<=n;k++) { x=a[k]; sub(/^[[:space:]]*/, "", x); sub(/.*name:[[:space:]]*/, "", x); sub(/[[:space:]]*}.*/, "", x); out(x) }; next }
  /^[[:space:]]*services:[[:space:]]*$/ { svc=1; si=ind($0); li=-1; next }
  /^[[:space:]]*image:[[:space:]]*\{/ { v=$0; sub(/.*name:[[:space:]]*/, "", v); sub(/[,}].*/, "", v); out(v); next }
  /^[[:space:]]*image:[[:space:]]*$/ { blk=1; bi=ind($0); next }
  /^[[:space:]]*image:[[:space:]]*[^[:space:]]/ { v=$0; sub(/^[[:space:]]*image:[[:space:]]*/, "", v); out(v) }')
for i in $I; do
  case "$i" in *:latest|*:latest@*) echo "ÉCHEC : l'image $i porte le tag latest : épinglez une version."; exit 1 ;; esac
  case "$i" in
    \$*) V=$(echo "$i" | sed -E 's/^\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?.*/\1/'); R=$(echo "$i" | sed -E 's/^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?//')
         X=$(echo "$Y" | sed -nE "s/^[[:space:]]+$V:[[:space:]]*[\"']?([^\"' ]+).*/\1/p" | head -1)
         [ -n "$X" ] || continue; i="$X$R" ;;
  esac
  case "$i" in
    *:latest|*:latest@*) echo "ÉCHEC : l'image $i porte le tag latest : épinglez une version."; exit 1 ;;
    *@sha256:*) ;;
    *) echo "${i##*/}" | grep -q ':' || { echo "ÉCHEC : l'image $i n'a pas de tag : épinglez une version."; exit 1; } ;;
  esac
done
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "registry/repositories?tags=true&per_page=100") || exit 1
echo "$J" | grep -q "\"name\":\"$H\"" || { echo "ÉCHEC : le registre du projet n'a pas d'image taguée $H, le commit de main. Deploy > Container Registry montre les tags présents."; exit 1; }
echo "Contrôle 03 réussi : l'image du commit ${H%"${H#???????}"} est au registre, et les images du pipeline sont épinglées."
