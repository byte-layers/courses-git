#!/bin/sh
# Contrôle 04 : Trivy scanne l'image du commit et la configuration, ses jobs bloquent le pipeline, et ils sont verts sur main
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
U=$(printf '\037')
# Chaque bloc de premier niveau sur une ligne : nom, extends et texte, séparés par le caractère 0x1f.
# Un nom entre guillemets ou suivi d'une ancre (&nom) est reconnu ; extends en ligne ou en liste.
B=$(echo "$Y" | awk -v U="$U" '
  function flush() { if (n!="") print n U e U t }
  /^[^[:space:]]/ { flush(); n=$0; sub(/[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); sub(/:$/, "", n); gsub(/^["'\'']|["'\'']$/, "", n); e=""; t=""; x=0; next }
  x && /^[[:space:]]+-[[:space:]]*/ { v=$0; sub(/^[[:space:]]+-[[:space:]]*/, "", v); e=e "," v; next }
  { x=0 }
  /^[[:space:]]+extends:/ { v=$0; sub(/^[[:space:]]+extends:[[:space:]]*/, "", v); gsub(/[][ "'\'']/, "", v); e=v; x=(v=="") }
  { t=t " " $0 }
  END { flush() }')
G=$(echo "$B" | awk -F"$U" '$1=="variables" || $1=="default" {print $3}')
JOBS=""
for k in image config; do
  case $k in image) R='trivy([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+(image|i)([[:space:]]|$)' ;; config) R='trivy([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+(config|conf)([[:space:]]|$)' ;; esac
  M=$(echo "$B" | awk -F"$U" -v U="$U" -v R="$R" '
    { name[NR]=$1; ext[NR]=$2; txt[NR]=$3; by[$1]=$3 }
    END { for (i=1;i<=NR;i++) { if (name[i] ~ /^\./ || name[i] ~ /^(variables|default|stages|workflow|include)$/) continue
          full=txt[i]; n=split(ext[i], es, ","); for (x=1;x<=n;x++) if (es[x]!="") full=full " " by[es[x]]
          if (full ~ R) print name[i] U full } }')
  [ -n "$M" ] || { echo "ÉCHEC : aucun job ne lance trivy $k dans le .gitlab-ci.yml de main sur GitLab (écrit en clair dans le job ou dans le modèle qu'il étend directement). Corrigez-le, puis poussez main."; exit 1; }
  echo "$M" | while IFS="$U" read -r n t; do
    echo "$t" | grep -qE -- '--exit-code[ =]1|TRIVY_EXIT_CODE:[[:space:]]*"?1' || { echo "ÉCHEC : le job $n lance trivy $k sans --exit-code 1 : il signale sans jamais faire échouer le job."; exit 1; }
    echo "$t" | grep -qE '\|\|[[:space:]]*(true|:|exit 0)([[:space:]]|$)|;[[:space:]]*(true|:)([[:space:]]|$)|exit_codes:' && { echo "ÉCHEC : le job $n peut laisser passer un échec (|| true, ; true ou allow_failure: exit_codes) : un scan doit bloquer."; exit 1; }
    if [ "$k" = image ]; then
      W="$t"; for v in $(echo "$t" | grep -oE '\$\{?[A-Za-z_][A-Za-z0-9_]*' | tr -d '${' | sort -u); do W="$W $(echo "$t $G" | grep -oE "$v:[[:space:]]*[^ ]+" | head -1)"; done
      echo "$W" | grep -q 'CI_COMMIT_SHA' || { echo "ÉCHEC : le job $n ne scanne pas l'image du commit (\$CI_REGISTRY_IMAGE:\$CI_COMMIT_SHA, directement ou par une variable)."; exit 1; }
    fi
  done || exit 1
  JOBS="$JOBS$(echo "$M" | cut -d"$U" -f1)
"
done
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&ref=main&per_page=1") || exit 1
P=$(echo "$J" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
[ -n "$P" ] || { echo "ÉCHEC : le dernier commit de main n'a pas de pipeline (voir le contrôle 01)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines/$P/jobs?per_page=100") || exit 1
L=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE "s/^[0-9]+,\"status\":\"([a-z_]+)\",\"stage\":\"[^\"]+\",\"name\":\"([^\"]+)\".*\"allow_failure\":(true|false).*/\2$U\1$U\3/p")
echo "$JOBS" | sort -u | while IFS= read -r j; do
  [ -n "$j" ] || continue
  S=$(echo "$L" | awk -F"$U" -v j="$j" '$1==j {print $2 " " $3; exit}')
  [ -n "$S" ] || { echo "ÉCHEC : le job $j n'a pas tourné dans le pipeline $P de main."; exit 1; }
  [ "${S#* }" = false ] || { echo "ÉCHEC : le job $j a allow_failure : son échec ne bloquerait pas le pipeline."; exit 1; }
  [ "${S% *}" = success ] || { echo "ÉCHEC : le job $j du pipeline $P de main est à l'état ${S% *} ; on attend success."; exit 1; }
done || exit 1
echo "Contrôle 04 réussi : $(echo "$JOBS" | sort -u | grep . | tr '\n' ',' | sed 's/,$//; s/,/, /g') scannent et bloquent, et sont verts sur main."
