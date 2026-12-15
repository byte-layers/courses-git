#!/bin/sh
# Contrôle 01 : le pipeline construit, vérifie et teste, et le dernier commit de main sur GitLab a un pipeline, un seul, vert
# Poids : 2
D=atelier/calculatrice
[ -d "$D/.git" ] || { echo "ÉCHEC : $D n'est pas un dépôt Git : git init -b main, dans $D."; exit 1; }
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
Y=$(sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//' "$F")
echo "$Y" | grep -q '^workflow:' || { echo "ÉCHEC : $F n'a pas de bloc workflow: (attendu : workflow, avec ses rules)."; exit 1; }
for c in "npm run build" "npm run lint" "npm (run )?test"; do
  echo "$Y" | grep -qE "$c" || { echo "ÉCHEC : aucun job de $F ne lance $(echo "$c" | sed 's/ (run )?/ /')."; exit 1; }
done
git -C "$D" fetch -q origin 2>/dev/null
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab : git push -u origin main, dans $D."; exit 1; }
git -C "$D" merge-base --is-ancestor main origin/main 2>/dev/null || { echo "ÉCHEC : votre main locale a des commits que GitLab n'a pas : poussez-la (git push, dans $D)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&per_page=20") || exit 1
L=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/^([0-9]+),"iid".*"status":"([a-z_]+)","source":"(push|merge_request_event)".*/\1 \2 \3/p')
N=$(echo "$L" | grep -c . || true)
[ "$N" -ge 1 ] || { echo "ÉCHEC : le commit ${H%"${H#???????}"} de main n'a aucun pipeline lancé par un push : workflow:rules l'écarte-t-il ? Ouvrez Build > Pipelines."; exit 1; }
[ "$N" -eq 1 ] || { echo "ÉCHEC : le commit ${H%"${H#???????}"} de main a $N pipelines lancés par un push ou une merge request ; on en attend un seul :"; echo "$L"; exit 1; }
S=$(echo "$L" | cut -d' ' -f2)
case "$S" in
  success) echo "Contrôle 01 réussi : le commit ${H%"${H#???????}"} de main a un pipeline, et il est vert." ;;
  created|pending|running|preparing|waiting_for_resource) echo "ÉCHEC : le pipeline de main tourne encore ($S) : relancez le contrôle quand il a fini."; exit 1 ;;
  *) echo "ÉCHEC : le pipeline de main est à l'état $S ; on attend success. Ouvrez-le dans Build > Pipelines et lisez le job en échec."; exit 1 ;;
esac
