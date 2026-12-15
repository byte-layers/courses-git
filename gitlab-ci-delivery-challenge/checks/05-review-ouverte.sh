#!/bin/sh
# Contrôle 05 : une merge request ouverte a sa review app, et son dernier commit n'a qu'un pipeline, de merge request
# Poids : 1
J=$(sh atelier/tools/api.sh "merge_requests?state=opened&per_page=1") || exit 1
B=$(echo "$J" | grep -oE '"source_branch":"[^"]+"' | head -1 | cut -d'"' -f4)
H=$(echo "$J" | grep -oE '"sha":"[0-9a-f]{40}"' | head -1 | cut -d'"' -f4)
[ -n "$B" ] || { echo "ÉCHEC : le projet n'a aucune merge request ouverte."; exit 1; }
G=$(printf '%s' "$B" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]/-/g' | cut -c1-63 | sed -E 's/^-+//; s/-+$//')
E=$(sh atelier/tools/api.sh "environments?name=review/$G") || exit 1
echo "$E" | grep -q '"state":"available"' || { echo "ÉCHEC : l'environnement review/$G de la branche $B n'est pas available (le nom attendu est review/ suivi de la branche réduite pour une URL, \$CI_COMMIT_REF_SLUG) : $(echo "$E" | grep -oE '"state":"[a-z]+"' | head -1 || echo absent)."; exit 1; }
echo "$E" | grep -qE '"external_url":"https?://' || { echo "ÉCHEC : l'environnement review/$G n'a pas d'url : la merge request ne pourra pas l'ouvrir."; exit 1; }
P=$(sh atelier/tools/api.sh "pipelines?sha=$H&per_page=20") || exit 1
L=$(echo "$P" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/^([0-9]+),"iid".*"source":"(push|merge_request_event)".*/\1 \2/p')
[ "$(echo "$L" | grep -c .)" -eq 1 ] && echo "$L" | grep -q ' merge_request_event$' || { echo "ÉCHEC : le dernier commit de $B a ces pipelines ; on en attend un seul, de merge request :"; echo "$L"; exit 1; }
echo "Contrôle 05 réussi : la merge request de $B a sa review app review/$G, et un seul pipeline par commit."
