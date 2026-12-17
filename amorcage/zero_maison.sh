# Lot « zéro maison » (17/12). Ocyan 14:01 UTC : « comment enlever l'entièreté des pièces maison MAINTENANT. les supprimer
# pour toujours. (les répertoriés quand même pour voir pour chacun le module officiel qui le remplace.) … je veux plus
# aucune pièce maison. » 14:02 : « on était pas sensé avoir un module qui détecte automatiquement tous les scripts maison
# pour les tuer? » -> osquery (registre ligne 112) + Conftest (ligne 158).
# 0. osquery (sudo, sur ton oui) ; 1. inventaire VPS + tour, module officiel de chaque pièce -> etat/pieces_maison.md ;
# 2. sur ton oui : arrêt + désactivation des unités et crons maison ; 3. sur ton oui : archive dans l'historique git de
# ~/empire-ia puis suppression du disque ; 4. recompte, sonde Gatus zero-maison, CPU avant/après.
# Gardé ce passage (et dit pourquoi) : ce que le dépôt GitOps livre, ce qu'une unité officielle ou Hermes appelle, et ce qui
# garde l'accès de Claude (connecteur MCP, pont Duet). Ces pièces deviennent des lignes TROU, une par lot.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_zero_maison.txt"; L="$E/zero_maison_complet.log"
I=~/.cache/zero-maison; mkdir -p "$I"; QUAND=$(date +%Y%m%d-%H%M)
r() { echo "$*" | tee -a "$S"; }
SSH="ssh -o BatchMode=yes -o ConnectTimeout=10 tour"
echo "ZÉRO MAISON lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
git -C "$G" checkout -q --detach origin/main
for f in amorcage/pieces_maison.py docs/PIECES_MAISON.md; do cp "$G/$f" "$I/"; done
gatus_verts() { curl -s 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin); v=sum(1 for e in d if e.get("results") and e["results"][-1].get("success"))
print("%d verts sur %d" % (v, len(d)))' 2>&1; }
refus10() { python3 -c '
import json,datetime,time,socket,os
p=os.path.expanduser("~/empire-ia/etat/admission/%s/decisions.jsonl"%socket.gethostname()); n=0
try: lignes=open(p).readlines()[-5000:]
except Exception: lignes=[]
for l in lignes:
    try:
        d=json.loads(l)
        if d.get("decision")=="refuse" and datetime.datetime.fromisoformat(d["ts"]).timestamp()>time.time()-600: n+=1
    except Exception: pass
print(n)'; }
inventaire() {  # $1 = avant|apres
  python3 "$I/pieces_maison.py" --tableau "$I/PIECES_MAISON.md" --depot "$G" --sortie "$I/vps_$1.json" 2>&1 | tee -a "$L"
  $SSH "mkdir -p ~/.cache/zero-maison ~/.cache/empire-ia-gitops-roles" 2>>"$L"
  scp -q -o BatchMode=yes "$I/pieces_maison.py" "$I/PIECES_MAISON.md" tour:.cache/zero-maison/ 2>>"$L"
  tar -C "$G" -cf - roles | $SSH "tar -C ~/.cache/empire-ia-gitops-roles -xf -" 2>>"$L"
  $SSH "python3 ~/.cache/zero-maison/pieces_maison.py --tableau ~/.cache/zero-maison/PIECES_MAISON.md --depot ~/.cache/empire-ia-gitops-roles --sortie ~/.cache/zero-maison/tour_$1.json" 2>&1 | tee -a "$L"
  scp -q -o BatchMode=yes "tour:.cache/zero-maison/tour_$1.json" "$I/" 2>>"$L"
}
compte() { python3 - "$I/vps_$1.json" "$I/tour_$1.json" <<'PY'
import json, sys
t = {}
for f in sys.argv[1:]:
    try: d = json.load(open(f))
    except Exception: continue
    for p in d["pieces"]: t[p["statut"]] = t.get(p["statut"], 0) + 1
    t["unités"] = t.get("unités", 0) + len(d["unites_maison"]); t["crons"] = t.get("crons", 0) + len(d["cron_maison"])
print("%d pièces maison (livrées par le dépôt %d, gardées %d, actives %d, ponctuelles %d, branchées dans Hermes %d) ; %d unités systemd maison ; %d lignes cron maison" % (
    sum(t.get(k, 0) for k in ("depot", "bloquee", "active", "ponctuelle", "hermes")), t.get("depot", 0), t.get("bloquee", 0),
    t.get("active", 0), t.get("ponctuelle", 0), t.get("hermes", 0), t.get("unités", 0), t.get("crons", 0)))
PY
}

r ""
r "=== 0. OSQUERY, le module qui détecte toute pièce maison (registre 112, osquery/osquery ★23 879) ==="
if command -v osqueryi >/dev/null; then r "   déjà installé : $(osqueryi --version 2>&1)"
else
  read -r -p "   OUI pour installer osquery sur le VPS et la tour (mot de passe sudo demandé ensuite) ? [oui/non] " R0 < /dev/tty
  r "   ta réponse : ${R0:-vide}"
  if [ "$R0" = "oui" ]; then
    ( cd "$G" && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps,tour --tags osquery -K ) 2>&1 | tee -a "$L" | grep -E "PLAY RECAP|ok=|failed=|fatal" | sed 's/^/   /' | tee -a "$S"
    r "   osquery VPS : $(osqueryi --version 2>&1 | head -1) ; tour : $($SSH 'osqueryi --version' 2>&1 | head -1)"
  fi
fi

r ""
r "=== 1. INVENTAIRE AVANT (lecture seule) ==="
r "   Gatus : $(gatus_verts) ; refus d'admission dans les 10 dernières min : $(refus10)"
sed -n '1,8p' "$E/eau.txt" 2>/dev/null | sed 's/^/   eau avant : /' | tee -a "$S"
inventaire avant
r "   $(compte avant)"
python3 - "$I/vps_avant.json" "$I/tour_avant.json" "$E/pieces_maison.md" <<'PY' 2>&1 | tee -a "$S"
import json, sys, urllib.request
try:
    st = json.load(urllib.request.urlopen("http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000", timeout=10))
    vert = {e["name"]: bool(e.get("results") and e["results"][-1].get("success")) for e in st}
except Exception:
    vert = {}
def en_service(sonde):
    if sonde in ("", "-"): return "non mesuré (pas de sonde)"
    noms = [n for n in vert if sonde in n]
    if not noms: return "PAS EN SERVICE (aucune sonde %s)" % sonde
    return "EN SERVICE" if all(vert[n] for n in noms) else "PAS EN SERVICE (%s rouge)" % ", ".join(n for n in noms if not vert[n])
lignes = ["# Pièces maison (inventaire du %s)" % __import__("time").strftime("%d/%m %H:%M"), ""]
trous = {}
for f in sys.argv[1:3]:
    try: d = json.load(open(f))
    except Exception: lignes.append("(%s illisible)" % f); continue
    lignes += ["## %s : %d pièces, %d unités maison, %d lignes cron maison" % (d["machine"], len(d["pieces"]), len(d["unites_maison"]), len(d["cron_maison"])), ""]
    lignes += ["| pièce | statut | pourquoi | ce qu'elle faisait | module officiel qui la remplace | remplaçant |", "|---|---|---|---|---|---|"]
    for p in sorted(d["pieces"], key=lambda p: (p["statut"], p["nom"])):
        es = en_service(p["sonde"])
        lignes.append("| %s | %s | %s | %s | %s | %s |" % (p["chemin"].replace("/home/godadmin", "~"), p["statut"], p["raison"], p["fonction"], p["remplacant"], es))
        if p["statut"] in ("active", "bloquee", "depot") and not es.startswith("EN SERVICE") and p["remplacant"] != "aucun : l'historique git garde chaque version":
            trous.setdefault((p["fonction"], p["remplacant"]), []).append(d["machine"] + ":" + p["nom"])
    lignes += ["", "Unités systemd maison :"] + ["- %s (%s) %s%s" % (u["nom"], u["actif"], u["description"], " : GARDÉE, garde l'accès de Claude" if u["garde_acces"] else "") for u in d["unites_maison"]]
    lignes += ["", "Cron maison :"] + ["- " + c for c in d["cron_maison"]] + [""]
lignes += ["## TROUS (fonction qui tournait et dont le remplaçant officiel n'est pas en service) : %d" % len(trous), ""]
for (fo, re_), qui in sorted(trous.items(), key=lambda x: -len(x[1])):
    lignes.append("- TROU : %s -> %s à mettre en service (%d pièces : %s)" % (fo, re_, len(qui), ", ".join(qui[:6]) + (" …" if len(qui) > 6 else "")))
open(sys.argv[3], "w").write("\n".join(lignes) + "\n")
print("   TROUS : %d (liste dans etat/pieces_maison.md)" % len(trous))
for (fo, re_), qui in sorted(trous.items(), key=lambda x: -len(x[1]))[:12]:
    print("   TROU : %s -> %s (%d pièces)" % (fo, re_, len(qui)))
PY
r "   liste complète, pièce par pièce : etat/pieces_maison.md"

r ""
r "=== 2. ARRÊT des unités et crons maison (VPS + tour), sauf celles qui gardent l'accès de Claude ==="
python3 -c '
import json,sys
for f in sys.argv[1:]:
    try: d=json.load(open(f))
    except Exception: continue
    for u in d["unites_maison"]: print("   %s : %s %s" % (d["machine"], u["nom"], "(GARDÉE : accès de Claude)" if u["garde_acces"] else ""))
    for c in d["cron_maison"]: print("   %s : cron %s" % (d["machine"], c[:120]))' "$I/vps_avant.json" "$I/tour_avant.json" | tee -a "$S"
read -r -p "   OUI pour arrêter et désactiver toutes les unités et lignes cron ci-dessus (sauf GARDÉES) ? [oui/non] " R2 < /dev/tty
r "   ta réponse : ${R2:-vide}"
arreter() {  # lit le JSON sur l'entrée standard ; tourne sur la machine elle-même
  python3 -c '
import json,subprocess,sys
d=json.load(sys.stdin)
u=[x["nom"] for x in d["unites_maison"] if not x["garde_acces"]]
for nom in sorted(u, key=lambda n: not n.endswith(".timer")):
    p=subprocess.run(["systemctl","--user","disable","--now",nom],capture_output=True,text=True)
    print("   %s : %s arrêtée (%s)" % (d["machine"], nom, subprocess.run(["systemctl","--user","is-active",nom],capture_output=True,text=True).stdout.strip()))
if d["cron_maison"]:
    cur=subprocess.run(["crontab","-l"],capture_output=True,text=True).stdout.splitlines()
    neuf=["#zero_maison "+l if l in d["cron_maison"] else l for l in cur]
    subprocess.run(["crontab","-"],input="\n".join(neuf)+"\n",text=True)
    print("   %s : %d lignes cron mises en commentaire" % (d["machine"], len(d["cron_maison"])))'
}
if [ "$R2" = "oui" ]; then
  arreter < "$I/vps_avant.json" | tee -a "$S"
  $SSH "$(declare -f arreter); arreter < ~/.cache/zero-maison/tour_avant.json" 2>&1 | tee -a "$S"
else r "   rien arrêté"; fi

r ""
r "=== 3. SUPPRESSION POUR TOUJOURS (l'historique git de ~/empire-ia garde chaque fichier, rien d'autre n'est gardé) ==="
r "   supprimées : les pièces actives et ponctuelles + les fichiers des unités arrêtées. Gardées : dépôt, appelées, accès."
R3=non
if [ "$R2" = "oui" ]; then
  read -r -p "   OUI pour supprimer du disque (VPS + tour) toutes les pièces actives et ponctuelles listées dans etat/pieces_maison.md ? [oui/non] " R3 < /dev/tty
fi
r "   ta réponse : ${R3:-vide}"
liste() {  # JSON sur l'entrée standard -> chemins absolus à supprimer, un par ligne
  python3 -c '
import json,os,sys
d=json.load(sys.stdin); h=os.path.expanduser("~")+"/"
c=[p["chemin"] for p in d["pieces"] if p["statut"] in ("active","ponctuelle")]
c+=[u["fichier"] for u in d["unites_maison"] if not u["garde_acces"] and u["fichier"].startswith(h+".config/systemd/user/")]
for x in sorted(set(c)):
    if x.startswith(h) and os.path.isfile(x) and not os.path.islink(x): print(x)'
}
archiver() {  # $1 = dossier d'archive ; liste sur l'entrée standard ; copie en gardant les chemins
  mkdir -p "$1"; while IFS= read -r f; do cp --parents -p "$f" "$1/" 2>/dev/null; done; crontab -l > "$1/crontab.txt" 2>/dev/null; echo "   $(hostname) : $(find "$1" -type f | wc -l) fichiers copiés dans l'archive"
}
effacer() {  # liste sur l'entrée standard, chemins absolus vérifiés un par un
  python3 -c '
import os,sys
h=os.path.expanduser("~")+"/"; n=0
for l in sys.stdin:
    x=l.rstrip("\n")
    if x.startswith(h) and len(x)>len(h)+3 and os.path.isfile(x) and not os.path.islink(x):
        os.remove(x); n+=1
print("   %s : %d fichiers supprimés" % (os.uname().nodename, n))'
  systemctl --user daemon-reload; systemctl --user reset-failed 2>/dev/null; true
}
if [ "$R3" = "oui" ]; then
  A=~/empire-ia/archives_maison/$QUAND
  liste < "$I/vps_avant.json" > "$I/vps_a_supprimer.txt"
  $SSH "$(declare -f liste); liste < ~/.cache/zero-maison/tour_avant.json > ~/.cache/zero-maison/tour_a_supprimer.txt" 2>>"$L"
  r "   à supprimer : VPS $(wc -l < "$I/vps_a_supprimer.txt") fichiers ; tour $($SSH 'wc -l < ~/.cache/zero-maison/tour_a_supprimer.txt' 2>&1) fichiers"
  archiver "$A/vps" < "$I/vps_a_supprimer.txt" | tee -a "$S"
  $SSH "$(declare -f archiver); archiver ~/.cache/zero-maison/archive < ~/.cache/zero-maison/tour_a_supprimer.txt" 2>&1 | tee -a "$S"
  mkdir -p "$A/tour"; $SSH "tar -C ~/.cache/zero-maison/archive -cf - ." 2>>"$L" | tar -C "$A/tour" -xf - 2>>"$L"
  git -C ~/empire-ia add -f -A "$A" >>"$L" 2>&1
  git -C ~/empire-ia -c user.name=empire-ia -c user.email=empire-ia@localhost commit -q -m "zéro maison : archive des pièces maison avant suppression ($QUAND)" -- "$A" >>"$L" 2>&1
  ARC=$(git -C ~/empire-ia log -1 --format=%h -- "$A" 2>/dev/null)
  if [ -n "$ARC" ] && git -C ~/empire-ia cat-file -e "$ARC:archives_maison/$QUAND" 2>/dev/null; then
    r "   archive dans l'historique git de ~/empire-ia : commit $ARC"
    effacer < "$I/vps_a_supprimer.txt" | tee -a "$S"
    $SSH "$(declare -f effacer); effacer < ~/.cache/zero-maison/tour_a_supprimer.txt; rm -rf ~/.cache/zero-maison/archive" 2>&1 | tee -a "$S"
    git -C ~/empire-ia rm -r -q --cached "archives_maison/$QUAND" >>"$L" 2>&1; rm -rf ~/empire-ia/archives_maison/"$QUAND"
    git -C ~/empire-ia add -A scripts services >>"$L" 2>&1
    git -C ~/empire-ia -c user.name=empire-ia -c user.email=empire-ia@localhost commit -q -m "zéro maison : pièces maison supprimées (archive au commit $ARC)" >>"$L" 2>&1
    r "   suppression enregistrée : commit $(git -C ~/empire-ia log -1 --format=%h). Pour revoir une pièce : git -C ~/empire-ia show $ARC --stat"
  else
    r "   ARRÊT : l'archive n'est pas dans l'historique git, rien supprimé (détail dans zero_maison_complet.log)"
  fi
else r "   rien supprimé"; fi

r ""
r "=== 4. APRÈS ==="
inventaire apres
r "   $(compte apres)"
r "   Gatus : $(gatus_verts) ; refus d'admission dans les 10 dernières min : $(refus10)"
( cd "$G" && git checkout -q --detach origin/valide && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags eau --skip-tags root ) >>"$L" 2>&1
N=$(python3 -c '
import json,sys
n=0
for f in sys.argv[1:]:
    try: d=json.load(open(f)); n+=len(d["pieces"])+len([u for u in d["unites_maison"]])
    except Exception: pass
print(n)' "$I/vps_apres.json" "$I/tour_apres.json")
if [ "$N" = "0" ]; then sh ~/.config/empire/gatus_pointer.sh zero-maison true >>"$L" 2>&1; r "   sonde zero-maison : VERTE (0 pièce maison)"
else sh ~/.config/empire/gatus_pointer.sh zero-maison false >>"$L" 2>&1; r "   sonde zero-maison : ROUGE, il reste $N pièces (celles du dépôt et celles qu'on appelle encore : les TROUS)"; fi
sleep 100; sed -n '1,8p' "$E/eau.txt" 2>/dev/null | sed 's/^/   eau après : /' | tee -a "$S"
r ""
r "ZÉRO MAISON terminé $(date '+%H:%M'). Liste pièce par pièce : etat/pieces_maison.md"
