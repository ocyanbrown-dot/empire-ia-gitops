# Étape 4 (lecture et Git seulement, aucun service démarré ni arrêté) :
#  a) cron/jobs.json de Hermes : Git garde la définition des tâches, pas leur état d'exécution
#     (filtre "clean" de Git, mécanisme officiel gitattributes, avec jq de jqlang/jq)
#  b) inventaire des modules depuis l'état réel, c) audit des noms et modules officiels copié dans etat/
E=~/empire-ia/etat; S="$E/diag_etape4.txt"; : > "$S"; C=~/.cache/empire-ia-gitops
# a) jq officiel 1.8.1 (binaire publié par jqlang/jq, empreinte vérifiée), au même endroit que le rôle hermes_config
JQ=$HOME/.local/bin/jq
if [ ! -x "$JQ" ]; then
  mkdir -p ~/.local/bin && cd ~/.local/bin && curl -fsSL -O https://github.com/jqlang/jq/releases/download/jq-1.8.1/jq-linux-amd64 \
  && curl -fsSL https://github.com/jqlang/jq/releases/download/jq-1.8.1/sha256sum.txt | grep ' jq-linux-amd64$' | sha256sum -c - >> "$S" \
  && mv jq-linux-amd64 jq && chmod 755 jq
fi
echo "jq : $JQ $($JQ --version)" >> "$S"
cd ~/.hermes || exit 1
grep -qx '!/.gitattributes' .gitignore || printf '!/.gitattributes\n' >> .gitignore
grep -qx 'cron/jobs.json filter=etat-hermes' .gitattributes 2>/dev/null || printf 'cron/jobs.json filter=etat-hermes\n' >> .gitattributes
FILTRE='.jobs |= map(with_entries(select(.key | (startswith("last_") or IN("state","monitor_state","next_run_at","failure_streak","fire_claim")) | not)) | if (.repeat | type) == "object" then del(.repeat.completed) else . end)'
git config filter.etat-hermes.clean "$JQ --indent 2 '$FILTRE'"
git add -f .gitignore .gitattributes && git add --renormalize cron/jobs.json
git -c user.name="Hermes" -c user.email="hermes@empire.local" commit -q -m "Hermes : cron/jobs.json suivi sans son état d'exécution

Pourquoi : jobs.json mélange la définition des tâches (horaire, prompt, script, modèle) et leur état
(last_run_at, next_run_at, compteurs). Le filtre clean de Git retire l'état avant la comparaison :
seul un vrai changement de tâche apparaît comme dérive." </dev/null && echo ".hermes : COMMITÉ $(git rev-parse --short HEAD)" >> "$S"
echo ".hermes : dérive $(git status --porcelain | wc -l)" >> "$S"; git status --porcelain >> "$S"
# b) inventaire des modules
git -C "$C" show origin/main:amorcage/inventaire_modules.sh > "$E/inventaire_modules.sh" && bash "$E/inventaire_modules.sh" >> "$S" 2>&1
# c) audit des noms et modules officiels
git -C "$C" show origin/main:docs/AUDIT_MODULES.md > "$E/audit_modules.md" && echo "audit : $(wc -l < "$E/audit_modules.md") lignes dans etat/audit_modules.md" >> "$S"
cat "$S"
