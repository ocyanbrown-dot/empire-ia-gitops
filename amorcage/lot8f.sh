# Lot 8f (16/12) : Bonjour sur le portable, suite du diagnostic (méthode systematic-debugging, avant toute réparation).
# Le lot 8e a trouvé une contradiction : 735 blocages de mdnsNSP.dll en 7 jours, mais « fournisseur de noms non
# inscrit ». La vérification passait par netsh, lancé à distance par SSH ; elle n'est pas fiable. Ce lot lit le
# catalogue directement dans le registre (64 bits, celui de LSASS, et 32 bits), les paquets LSA, et le détail des
# blocages (processus, fichier, jour). Lecture seule : rien n'est changé sur le portable.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot8f.txt"; echo "lot 8f lancé $(date -u +%FT%TZ)" > "$S"
if timeout 5 bash -c '</dev/tcp/100.64.0.3/22' 2>/dev/null; then
  ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags bonjour 2>&1 ) > "$E/lot8f_portable.log"
  echo "portable : $(grep -E '^portable +:' "$E/lot8f_portable.log" | tr -s ' ')" >> "$S"
  python3 - "$E/lot8f_portable.log" >> "$S" <<'PY'
import sys, re, json
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
m = re.search(r'"portable_bonjour_diag\.output": \[(.*?)\n\s*\]', t, re.S)
if not m: print("   diagnostic absent, voir lot8f_portable.log"); sys.exit()
for l in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)):
    try: l = json.loads('"' + l + '"')
    except Exception: pass
    print("   " + l)
PY
  grep -E '^fatal' -A2 "$E/lot8f_portable.log" | head -4 | cut -c1-200 >> "$S"
else echo "portable : port 22 fermé sur 100.64.0.3 (portable éteint ou hors maillage)" >> "$S"; fi
echo "lot 8f fini $(date -u +%FT%TZ)" >> "$S"; cat "$S"
