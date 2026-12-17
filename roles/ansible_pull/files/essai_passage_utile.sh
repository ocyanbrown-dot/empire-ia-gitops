#!/bin/bash
# Essai de passage_utile.sh (CI, ci/verifs.sh) : un dépôt Git jetable, quatre commits, la réponse attendue pour chacun.
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd)/passage_utile.sh
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
cd "$d"; git init -q; git config user.email essai@local; git config user.name essai
mkdir -p roles/ra/tasks roles/rb/tasks docs slo
echo 'src: "{{ playbook_dir }}/slo/"' > roles/ra/tasks/main.yml
echo '- debug: msg=rb' > roles/rb/tasks/main.yml
echo x > docs/LU.md; echo x > docs/AUTRE.md; echo x > CHANGEMENTS.md; echo x > slo/a.yaml; echo '# docs/LU.md' > site.yml
git add -A; git commit -qm c0; c0=$(git rev-parse HEAD)
v() { local att=$1 obt; obt=$(bash "$S" "$d" "$c0" ra | tr '\n' ' '); [ "$obt" = "$att" ] || { echo "ÉCHEC : attendu « $att », obtenu « $obt »"; exit 1; }; git reset -q --hard "$c0"; }
echo y >> CHANGEMENTS.md; echo y >> roles/rb/tasks/main.yml; echo y >> docs/AUTRE.md; git commit -qam c; v ""
echo y >> roles/ra/tasks/main.yml; git commit -qam c; v "roles/ra/tasks/main.yml "
echo y >> slo/a.yaml; git commit -qam c; v "slo/a.yaml "
echo y >> docs/LU.md; git commit -qam c; v "docs/LU.md "
bash "$S" "$d" 0000000000000000000000000000000000000000 ra >/dev/null && { echo "ÉCHEC : commit inconnu accepté"; exit 1; }
echo PASSAGE_UTILE_OK
