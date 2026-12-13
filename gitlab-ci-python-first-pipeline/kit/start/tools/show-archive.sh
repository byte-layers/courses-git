#!/bin/sh
# Liste le contenu de l'archive ipconvert.tar.gz produite par le dernier
# job package-job réussi de la branche donnée (develop par défaut).
# Lance depuis le dossier du lab : sh atelier/tools/show-archive.sh [branche]
B=${1:-develop}
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone : refaites 01.1."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
T=$(mktemp)
if ! curl -fsSL "$A/jobs/artifacts/$B/raw/ipconvert.tar.gz?job=package-job" -o "$T" 2>/dev/null || [ ! -s "$T" ]; then
  rm -f "$T"; echo "Pas d'archive : le job package-job de $B a-t-il réussi ? (projet public requis)"; exit 1
fi
tar tzf "$T"; S=$?; rm -f "$T"; exit $S
