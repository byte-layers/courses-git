#!/bin/sh
# Contrôle 06 : la review app de la merge request fusionnée est arrêtée, et le pipeline sait l'arrêter seul
# Poids : 1
F=atelier/calculatrice/.gitlab-ci.yml
grep -qE '^[[:space:]]*on_stop:' "$F" || { echo "ÉCHEC : aucun environment n'a de on_stop dans $F."; exit 1; }
grep -qE '^[[:space:]]*auto_stop_in:' "$F" || { echo "ÉCHEC : aucun environment n'a d'auto_stop_in dans $F."; exit 1; }
J=$(sh atelier/tools/api.sh "merge_requests?state=merged&per_page=1") || exit 1
B=$(echo "$J" | grep -oE '"source_branch":"[^"]+"' | head -1 | cut -d'"' -f4)
[ -n "$B" ] || { echo "ÉCHEC : le projet n'a aucune merge request fusionnée."; exit 1; }
G=$(printf '%s' "$B" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]/-/g' | cut -c1-63 | sed -E 's/^-+//; s/-+$//')
E=$(sh atelier/tools/api.sh "environments?name=review/$G") || exit 1
S=$(echo "$E" | grep -oE '"state":"[a-z]+"' | head -1 | cut -d'"' -f4)
case "$S" in
  stopped) echo "Contrôle 06 réussi : review/$G, de la branche fusionnée $B, est arrêté." ;;
  stopping) echo "ÉCHEC : review/$G s'arrête encore (stopping) : relancez le contrôle dans une minute."; exit 1 ;;
  *) echo "ÉCHEC : review/$G, de la branche fusionnée $B, est à l'état ${S:-absent} ; on attend stopped."; exit 1 ;;
esac
