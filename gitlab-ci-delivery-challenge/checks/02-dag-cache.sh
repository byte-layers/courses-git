#!/bin/sh
# Contrôle 02 : les tests partent sans attendre la construction (needs), et le cache npm suit package-lock.json
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
echo "$Y" | grep -A3 -E 'files:' | grep -q 'package-lock.json' || { echo "ÉCHEC : aucun cache: key: files: ne cite package-lock.json dans le .gitlab-ci.yml de main sur GitLab."; exit 1; }
# Les jobs qui lancent les tests ; vide si la commande est dans un modèle étendu : tout job compte alors
T=$(echo "$Y" | awk '/^[^[:space:]]/ { n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n) } /npm (run )?test/ && n !~ /^\./ { printf "|%s|", n }')
# Les jobs qui lancent la construction, lus de la même façon
B=$(echo "$Y" | awk '/^[^[:space:]]/ { n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n) } /npm run build/ && n !~ /^\./ { printf "|%s|", n }')
# Un job qui n'est ni un modèle caché, ni manuel, ni un arrêt d'environnement, hors du premier stage, avec needs: []
Z=$(echo "$Y" | awk -v T="$T" '
  function flush() { if (n!="" && n !~ /^(\.|(default|workflow|variables|stages|include)$)/ && z && !m && st!=first && (T=="" || index(T, "|" n "|"))) print n }
  sl && /^[[:space:]]+-/ { v=$0; sub(/^[[:space:]]+-[[:space:]]*/, "", v); gsub(/["'\'']/, "", v); if (first=="" && v!=".pre") first=v; next }
  /^stages:[[:space:]]*\[/ { v=$0; sub(/^[^[]*\[/, "", v); sub(/\].*/, "", v); split(v, a, ","); for (k=1;k in a;k++) { x=a[k]; gsub(/[ "'\'']/, "", x); if (first=="" && x!=".pre") first=x } }
  /^[^[:space:]]/ { flush(); n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n); z=0; m=0; st="test"; sl=($0 ~ /^stages:[[:space:]]*$/); next }
  /^[[:space:]]+stage:/ { v=$0; sub(/^[[:space:]]+stage:[[:space:]]*/, "", v); gsub(/["'\'' ]/, "", v); st=v }
  /^[[:space:]]+needs:[[:space:]]*\[[[:space:]]*\]/ { z=1 }
  /when:[[:space:]]*manual|action:[[:space:]]*stop/ { m=1 }
  END { flush(); if (first=="") first="build" }' | head -1)
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&ref=main&per_page=1") || exit 1
P=$(echo "$J" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
[ -n "$P" ] || { echo "ÉCHEC : le dernier commit de main n'a pas de pipeline (voir le contrôle 01)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines/$P/jobs?per_page=100") || exit 1
R=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' \
  | sed -nE 's/^[0-9]+,"status":"[a-z_]+","stage":"([^"]+)","name":"([^"]+)".*"started_at":"([^"]+)","finished_at":"([^"]+)".*/\1|\2|\3|\4/p' \
  | awk -F'|' -v T="$T" -v B="$B" '{ s[NR]=$1; n[NR]=$2; a[NR]=$3; b[NR]=$4 }
    END { for (i=1;i<=NR;i++) for (j=1;j<=NR;j++) if (s[i]!=s[j] && (T=="" || index(T, "|" n[i] "|")) && (B=="" || index(B, "|" n[j] "|")) && a[j] < b[i] && a[i] < b[j]) { print n[i] " (" s[i] ") et " n[j] " (" s[j] ")"; exit } }')
if [ -n "$R" ]; then echo "Contrôle 02 réussi : $R ont tourné en même temps, et le cache npm suit package-lock.json."
elif [ -n "$Z" ]; then echo "Contrôle 02 réussi : $Z a needs: [] et part dès le début du pipeline, et le cache npm suit package-lock.json. (Dans le pipeline $P, la file des runners n'a pas fait se chevaucher deux stages.)"
else echo "ÉCHEC : dans le pipeline $P de main, les tests ne tournent pas en même temps que la construction, et leur job n'a pas needs: [] : ils l'attendent."; exit 1; fi
