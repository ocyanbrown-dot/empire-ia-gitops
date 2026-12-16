# Lot 8h (16/12) : restauration du système du portable. Le lot 8g a réparé Bonjour (0 refus en 15 min contre 37
# l'heure d'avant) mais n'a pas pu créer de point de restauration : un service nécessaire est désactivé.
# Ce lot lit quel service, depuis quand et par qui (journal Système 7040), et s'il y a une stratégie de groupe.
# Sans stratégie : réglage d'origine de Windows remis (VSS et swprv en manuel), protection de C: activée avec un
# plafond de 5 % du disque, point de restauration créé puis vérifié. Avec stratégie : rien touché, rapport.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot8h.txt"; echo "lot 8h lancé $(date -u +%FT%TZ)" > "$S"
if timeout 5 bash -c '</dev/tcp/100.64.0.3/22' 2>/dev/null; then
  ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags restauration 2>&1 ) > "$E/lot8h_portable.log"
  echo "portable : $(grep -E '^portable +:' "$E/lot8h_portable.log" | tr -s ' ')" >> "$S"
  python3 - "$E/lot8h_portable.log" >> "$S" <<'PY'
import sys, re, json
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
m = re.search(r'"portable_restauration.output": \[(.*?)\n\s*\]', t, re.S)
if not m: print("   diagnostic absent, voir lot8h_portable.log"); sys.exit()
for l in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)):
    try: l = json.loads('"' + l + '"')
    except Exception: pass
    print("   " + l)
PY
  grep -E '^fatal' -A2 "$E/lot8h_portable.log" | head -4 | cut -c1-200 >> "$S"
else echo "portable : port 22 fermé sur 100.64.0.3 (portable éteint ou hors maillage)" >> "$S"; fi
echo "lot 8h fini $(date -u +%FT%TZ)" >> "$S"; cat "$S"
