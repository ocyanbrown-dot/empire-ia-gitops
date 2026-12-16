# Lot 8e (16/12) : règle d'Ocyan 18:45 UTC « face à une erreur… réparer correctement pour que l'erreur ne revienne
# plus », jamais supprimer pour la faire taire. Méthode : compétence systematic-debugging (obra/superpowers).
#  A. Doctrine : la règle va dans DECISIONS.md et TES-PAROLES-EN-ACTE.md ; registre 325 posé.
#  B. Portable, fenêtre « mdnsNSP.dll bloqué » : diagnostic de la cause racine (lecture seule, rien n'est changé).
#     La réparation (désinscrire le fournisseur de noms de Bonjour, garder Bonjour et la protection LSA) attend
#     le oui d'Ocyan : c'est un réglage système du portable.
# Peut tourner pendant le lot 8d.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot8e.txt"; echo "lot 8e lancé $(date -u +%FT%TZ)" > "$S"
REG="- $(date +%F) (lot 8e) RÈGLE d'Ocyan 16/12 18:45 UTC : face à une erreur, trouver la cause racine et réparer pour qu'elle ne revienne plus ; jamais supprimer quelque chose pour faire taire une erreur (« comportement de lâche/lazy »). Méthode : obra/superpowers systematic-debugging + verification-before-completion. Restent seulement les suppressions qu'Ocyan a demandées lui-même."
for f in ~/empire-ia/DECISIONS.md ~/empire-ia/TES-PAROLES-EN-ACTE.md; do
  [ -f "$f" ] && ! grep -q 'comportement de lâche/lazy' "$f" && printf '\n%s\n' "$REG" >> "$f" && echo "A. doctrine écrite dans $(basename "$f")" >> "$S"
done
cp "$G/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "A. registre posé : $(grep -c '^| [0-9]' ~/empire-ia/etat/registre_modules.md) modules" >> "$S"
if timeout 5 bash -c '</dev/tcp/100.64.0.3/22' 2>/dev/null; then
  ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags bonjour 2>&1 ) > "$E/lot8e_portable.log"
  echo "B. portable : $(grep -E '^portable +:' "$E/lot8e_portable.log" | tr -s ' ')" >> "$S"
  python3 - "$E/lot8e_portable.log" >> "$S" <<'PY'
import sys, re
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
m = re.search(r'"portable_bonjour_diag\.output": \[(.*?)\]', t, re.S)
for l in (re.findall(r'"(.*?)"', m.group(1)) if m else ["diagnostic absent, voir lot8e_portable.log"]): print("   " + l)
PY
  grep -E '^fatal' -A2 "$E/lot8e_portable.log" | head -4 | cut -c1-200 >> "$S"
else echo "B. portable : port 22 fermé sur 100.64.0.3 (portable éteint ou hors maillage), diagnostic à refaire" >> "$S"; fi
echo "lot 8e fini $(date -u +%FT%TZ)" >> "$S"; cat "$S"
