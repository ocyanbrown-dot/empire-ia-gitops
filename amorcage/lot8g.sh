# Lot 8g (16/12) : réparation de la cause des blocages de mdnsNSP.dll sur le portable, après le diagnostic 8f.
# Cause prouvée par 8f : Bonjour inscrit mdnsNSP.dll comme fournisseur de noms dans le catalogue Winsock
# (Catalog_Entries64\000000000006 et Catalog_Entries\000000000006, actifs). Tout processus qui résout un nom
# charge donc cette DLL, y compris les svchost protégés qui n'acceptent que du code signé Microsoft :
# 741 refus (événement 3033) en 7 jours, 536 le 16/12. Windows résout déjà les noms .local lui-même (mDNS actif).
# Réparation : la fonction de désinscription officielle de la DLL (regsvr32 /u), précédée d'un point de restauration.
# Bonjour, son service et la protection LSA restent en place. Retour arrière : regsvr32 sur la même DLL.
# Preuve : 15 minutes après : refus 3033 depuis la réparation (contre l'heure d'avant), entrées Bonjour restantes au
# catalogue (attendu 0), nom .local du portable résolu avant et après, service Bonjour toujours en marche.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops
git -C "$G" merge -q --ff-only origin/main 2>/dev/null
S="$E/resume_lot8g.txt"; echo "lot 8g lancé $(date -u +%FT%TZ)" > "$S"
if ! timeout 5 bash -c '</dev/tcp/100.64.0.3/22' 2>/dev/null; then
  echo "portable : port 22 fermé sur 100.64.0.3 (portable éteint ou hors maillage), rien fait" >> "$S"; cat "$S"; exit 0; fi
( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags bonjour -e portable_bonjour_reparer=true 2>&1 ) > "$E/lot8g_portable.log"
echo "portable : $(grep -E '^portable +:' "$E/lot8g_portable.log" | tr -s ' ')" >> "$S"
python3 - "$E/lot8g_portable.log" >> "$S" <<'PY'
import sys, re, json
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
for var in ('portable_bonjour_reparation.output', 'portable_bonjour_diag.output'):
    m = re.search(r'"' + re.escape(var) + r'": \[(.*?)\n\s*\]', t, re.S)
    print("  " + ("réparation" if 'reparation' in var else "diagnostic avant réparation") + (" :" if m else " : absent"))
    if not m: continue
    for l in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)):
        try: l = json.loads('"' + l + '"')
        except Exception: pass
        if 'diag' in var and not l.startswith(('entrees_catalogue', 'blocages_par_jour')): continue
        print("   " + l)
PY
grep -E '^fatal' -A2 "$E/lot8g_portable.log" | head -4 | cut -c1-200 >> "$S"
T=$(date -u +%FT%TZ); echo "réparation finie $T, mesure dans 15 min" >> "$S"
sleep 900
( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit portable --tags bonjour -e portable_bonjour_mesure_depuis="$T" 2>&1 ) > "$E/lot8g_mesure.log"
M=$(grep -oE 'refus_depuis_reparation=[^"]*' "$E/lot8g_mesure.log" | head -1)
echo "mesure : ${M:-absente, voir lot8g_mesure.log}" >> "$S"
echo "lot 8g fini $(date -u +%FT%TZ)" >> "$S"; cat "$S"
