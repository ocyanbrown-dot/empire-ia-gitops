# Lot 10c (17/12) : chaîne des Reels, partie « avis d'Ocyan et juge » posée, et cause exacte de chaque rouge de production.
# Pas de sudo : partie godadmin seulement, l'application automatique reste en pause.
# Chaque ligne dit quelle partie de la chaîne des Reels elle répare ou explique.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot10c.txt"; L="$E/lot10c_complet.log"; A="$E/a_juger"
r() { echo "$*" | tee -a "$S"; }
echo "LOT 10c lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
if ! git -C "$G" cat-file -e origin/valide:roles/production_juge/files/juge_fiabilite.py 2>/dev/null; then
  r "ARRÊT : la version vérifiée par GitHub n'a pas encore le compteur du juge. Rien touché. Relance dans 5 minutes."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide

r ""
r "=== 1. CHAÎNE : AVIS D'OCYAN -> JUGE (compteur de fiabilité du juge) ==="
r "   cause trouvée : tes NON dits dans la conversation (Grace 14/12 REEL_3, 15/12 REEL_1/2/3, Nicole 13/12 REEL_3) ont été"
r "   écrits par Hermes avec « par: hermes » dans approbations.jsonl. Le compteur écarte exprès tout ce qu'écrit Hermes"
r "   (pour ne jamais prendre un retrait d'Hermes pour ton avis), donc il lisait 0. Ta parole est pourtant gardée à part"
r "   dans verdict_ocyan.json avec la source « parole d'Ocyan »."
r "   réparation : le compteur lit aussi ces lignes-là (et seulement celles-là). Géré par GitOps, rôle production_juge."
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps \
    --tags production_juge --skip-tags root 2>&1 ) >> "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | tee -a "$S"
grep -E '^vps +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
python3 - "$E/juge_fiabilite.json" <<'PY' 2>&1 | tee -a "$S"
import json, sys
d = json.load(open(sys.argv[1]))
print("   compteur maintenant : %s ; tes verdicts lus : %s %s" % (d["statut"], d.get("n_ocyan"), d.get("n_ocyan_par_source")))
print("   comparés au juge : %s, d'accord : %s (accord %s), désaccords : %s" % (d["n_verdicts"], d["n_accords"], d["accord_ocyan"], d["desaccords"]))
for x in d.get("raisons", []):
    print("   encore rouge parce que : " + x)
PY

r ""
r "=== 2. CHAÎNE : AVIS D'OCYAN (les 10 Reels rendus que tu n'as pas jugés, moins de 4 Mo chacun) ==="
mkdir -p "$A"
EST_FF=tour; ssh -o BatchMode=yes -o ConnectTimeout=15 tour 'command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null' || EST_FF=vps
r "   ffmpeg (FFmpeg officiel) utilisé sur : $EST_FF"
# Un seul inventaire de toutes les copies (tour et VPS) au lieu d'une recherche par Reel.
INV=/tmp/a_juger_inventaire.txt
{ ssh -n -o BatchMode=yes tour "find /mnt/hdd/media-out /mnt/hdd/travail /tmp -name '*_REEL_*.mp4' -size +0 -printf 'tour %T@ %s %p\n' 2>/dev/null";
  find ~/empire-ia ~/duet -path '*/sauvegardes' -prune -o -name '*_REEL_*.mp4' -size +0 -printf 'vps %T@ %s %p\n' 2>/dev/null; } > "$INV"
r "   copies de Reels trouvées : $(wc -l < "$INV") (tour et VPS)"
i=0
while read -r NOM ENVOI; do
  i=$((i+1)); N=$(printf '%02d' $i); T=$(date -d "$ENVOI" +%s)
  # Le fichier que tu as reçu = media-out/ready de la tour au moment de l'envoi. S'il a été re-rendu depuis, on prend
  # la copie la plus récente d'AVANT l'envoi (tour ou VPS) et on le dit.
  CAND=$(grep -F "/$NOM.mp4" "$INV")
  PRET=$(echo "$CAND" | awk '$4 ~ /\/media-out\/ready\//' | head -1)
  if [ -n "$PRET" ] && [ "$(echo "$PRET" | awk '{printf "%d",$2}')" -le "$T" ]; then
    CH="$PRET"; QUI="exactement le fichier reçu (pas touché depuis l'envoi)"
  else
    CH=$(echo "$CAND" | awk -v t="$T" '$2+0 <= t' | sort -k2,2n | tail -1)
    if [ -n "$CH" ]; then QUI="re-rendu après l'envoi : copie la plus proche d'AVANT l'envoi ($(date -d @"$(echo "$CH" | awk '{printf "%d",$2}')" '+%d/%m %H:%M'))"
    else CH=$(echo "$CAND" | sort -k2,2n | tail -1); QUI="ATTENTION : aucune copie d'avant l'envoi, version rendue après"; fi
  fi
  if [ -z "$CH" ]; then r "   $N $NOM : INTROUVABLE (ni sur la tour ni sur le VPS)"; continue; fi
  OU=$(echo "$CH" | awk '{print $1}'); SRC=$(echo "$CH" | cut -d' ' -f4-)
  J=/tmp/a_juger_$NOM; OUT="$A/${N}_$NOM.mp4"
  enc() {  # $1 = machine, $2 = entrée, $3 = sortie, $4 = facteur de débit (%)
    local cmd="d=\$(ffprobe -v error -show_entries format=duration -of csv=p=0 '$2'); v=\$(python3 -c \"import sys;d=float(sys.argv[1]);print(max(300,min(6000,int(3500*8/d*$4/100)-96)))\" \$d);
      ffmpeg -nostdin -y -v error -i '$2' -map 0:v:0 -map 0:a? -vf 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1' \
      -c:v libx264 -preset slow -b:v \${v}k -maxrate \${v}k -bufsize \$((v*2))k -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart '$3'"
    if [ "$1" = tour ]; then ssh -n -o BatchMode=yes tour "$cmd"; else sh -c "$cmd"; fi
  }
  # La source va là où tourne ffmpeg (la tour d'abord : le VPS reste léger).
  if [ "$EST_FF" = tour ]; then
    [ "$OU" = vps ] && scp -q "$SRC" "tour:$J.src.mp4" && SRC="$J.src.mp4"
  else
    [ "$OU" = tour ] && scp -q "tour:$SRC" "$J.src.mp4" && SRC="$J.src.mp4"
  fi
  ok=0
  for f in 95 75 55; do
    enc "$EST_FF" "$SRC" "$J.mp4" $f >>"$L" 2>&1 || continue
    if [ "$EST_FF" = tour ]; then scp -q "tour:$J.mp4" "$OUT"; else cp "$J.mp4" "$OUT"; fi
    [ "$(stat -c %s "$OUT" 2>/dev/null || echo 0)" -lt 3900000 ] && { ok=1; break; }
  done
  [ "$EST_FF" = tour ] && ssh -n -o BatchMode=yes tour "rm -f '$J.mp4' '$J.src.mp4'"
  rm -f "$J.mp4" "$J.src.mp4"
  if [ $ok = 1 ]; then
    INFO=$(ffprobe -v error -show_entries stream=codec_type,width,height:format=duration -of json "$OUT" 2>/dev/null | python3 -c '
import json,sys; d=json.load(sys.stdin); v=[s for s in d["streams"] if s["codec_type"]=="video"]; a=[s for s in d["streams"] if s["codec_type"]=="audio"]
print("%sx%s, %.1f s, son %s" % (v[0].get("width"), v[0].get("height"), float(d["format"]["duration"]), "oui" if a else "NON (la source n en a pas)"))' 2>/dev/null)
    r "   $N $NOM : $(( $(stat -c %s "$OUT") / 1024 )) Ko, $INFO ; $QUI ; source $OU:$SRC"
    printf '%s\t%s\t%s\t%s\n' "${N}_$NOM.mp4" "$ENVOI" "$QUI" "$OU:$(echo "$CH" | cut -d' ' -f4-)" >> "$A/index.tsv.tmp"
  else
    r "   $N $NOM : ÉCHEC de l'encodage sous 4 Mo (détail dans lot10c_complet.log)"
  fi
done <<'LISTE'
alwaysgraceblair_2026-12-16_REEL_2 2026-12-14T02:20:49-05:00
alwaysgraceblair_2026-12-16_REEL_3 2026-12-14T02:20:57-05:00
alwaysgraceblair_2026-12-14_REEL_1 2026-12-12T17:12:56-05:00
alwaysgraceblair_2026-12-14_REEL_2 2026-12-14T02:20:06-05:00
alwaysgraceblair_2026-12-13_REEL_1 2026-12-12T17:19:07-05:00
alwaysgraceblair_2026-12-13_REEL_2 2026-12-12T17:18:58-05:00
alwaysgraceblair_2026-12-13_REEL_3 2026-12-12T17:13:06-05:00
alwaysgraceblair_2026-12-12_REEL_1 2026-12-12T17:19:25-05:00
alwaysgraceblair_2026-12-12_REEL_3 2026-12-12T17:19:16-05:00
nicoleandjacques_2026-12-14_REEL_3 2026-12-14T02:20:40-05:00
LISTE
{ printf 'fichier\tenvoye_a_ocyan\tversion\tsource\n'; cat "$A/index.tsv.tmp" 2>/dev/null; } > "$A/index.tsv"; rm -f "$A/index.tsv.tmp" "$INV"
r "   dossier : etat/a_juger ($(ls "$A"/*.mp4 2>/dev/null | wc -l) vidéos, index.tsv)"

r ""
r "=== 3. CAUSE DE CHAQUE ROUGE DE PRODUCTION (relevé live, rien changé) ==="
python3 - "$E" <<'PY' 2>&1 | tee -a "$S"
import json, os, sys, glob, subprocess, datetime
E = sys.argv[1]; R = os.path.dirname(E)
def lire(p, d=None):
    try: return json.load(open(p))
    except Exception: return d
def derniere_ligne(p):
    try:
        l = [x for x in open(p, encoding="utf-8", errors="replace").read().replace("}{", "}\n{").splitlines() if x.strip()]
        return json.loads(l[-1])
    except Exception: return {}
crans = (lire(os.path.join(R, "logs/routeur_crans.json"), {}) or {})
print("   Modèles joignables (routeur, mesuré %s) :" % crans.get("mesure_le"))
for c in crans.get("crans", []):
    print("     cran %s %-9s %s %s" % (c.get("cran"), c.get("modele"), "OUI" if c.get("joignable") else "non",
                                  (c.get("erreur") or "")[:110]))
hb = derniere_ligne(os.path.join(R, "logs/heartbeat.jsonl"))
print("   heartbeat-ame (Hermes, battement toutes les 40 min) : dernier battement %s." % hb.get("ts"))
print("     cause : Hermes n'a plus de modèle depuis ce battement (Claude refuse jusqu'à 07:00, limite de la semaine ;")
print("     GLM vide jusqu'à lundi). Pas de modèle = pas de battement. Revient seul avec Hermes sur Claude à 07:02.")
print("   l49-proactivite : pointé par heartbeat_prod.py seulement après un vrai battement de heartbeat-ame : même cause.")
s = lire(os.path.join(E, "public/sortie.json"), {}) or {}
print("   taches-lancees-jour = %s : les tâches du jour sont lancées par le battement d'Hermes : même cause." % s.get("taches_lancees_jour"))
ap = [json.loads(l) for l in open(os.path.join(E, "approbations.jsonl"), encoding="utf-8") if l.strip()]
oui = sum(1 for d in ap if str(d.get("reponse") or "").strip().upper() == "OUI" and d.get("par") != "hermes")
print("   publication-recente : dernière publication %s (%s jours). Tes OUI au total : %s. Stock approuvé du 17 au 19 : 0." %
      (s.get("derniere_publication"), s.get("jours_depuis_publication"), oui))
print("     cause : rien ne part sans ton OUI (juge pas calibré) ; aucun Reel n'a eu ton OUI. Rouge vrai : il dit l'état réel.")
import re
try:
    brut = open(os.path.join(E, "workflow/alwaysgraceblair/dernier.json"), encoding="utf-8").read()
    m = re.search(r"aucun cran joignable[^\"]*", brut)
    print("   rendu E5 (Grace), dernier cycle : " + (m.group(0) if m else "pas d'échec de cran dans le dernier cycle"))
except OSError as x:
    print("   rendu E5 (Grace) : dernier cycle illisible (%s)" % x)
try:
    g = subprocess.run(["grep", "-rn", "--include=*.py", "--include=*.json", "decisions_pourquoi", os.path.join(R, "scripts"),
                        os.path.join(R, "config"), os.path.join(R, "bibliotheque")], capture_output=True, text=True, timeout=60).stdout.splitlines()
    print("   classe decisions_pourquoi définie à : " + " | ".join(x[:150] for x in g[:4]))
except Exception as x:
    print("   classe decisions_pourquoi : recherche impossible (%s)" % x)
print("     cause : le cran « code » ne suffit pas pour cette classe et tous les crans de modèle sont non joignables")
print("     (liste plus haut : Claude limite de la semaine jusqu'à 07:00, GLM vide, Ollama retiré de la tour). Revient avec Claude à 07:00.")
n = lire(os.path.join(E, "workflow/nicoleandjacques/refus.json"), {}) or {}
print("   Nicole, aucun cycle : %s" % n.get("refus"))
print("     cause : la chaîne de Nicole n'a ni dossier de sources ni gabarit de texte. Selon ta règle du 17/12, la source")
print("     sera une virale disséquée et le gabarit sa police et sa place : se règle avec la chasse et la fiche (lot suivant).")
PY

r ""
r "=== 4. QUI A VIDÉ GLM : L'APPELANT SANS NOM (« inconnu, outils », 615 appels, 36 M jetons) ==="
python3 - <<'PY' 2>&1 | tee -a "$S"
import collections, json, os
P = os.path.expanduser("~/empire-ia/porte/logs/porte.jsonl")
CONTENU = ("prompt", "message", "contenu", "texte", "content", "corps", "body", "messages", "system")
cles = collections.Counter(); vals = collections.defaultdict(collections.Counter); n = 0; e_tot = 0
rangs = collections.Counter()
for l in open(P, encoding="utf-8", errors="replace"):
    try: d = json.loads(l)
    except Exception: continue
    if d.get("appelant") != "bascule_quota" or d.get("role") or not d.get("outils") or str(d.get("ts", "")) < "2026-12-15T14:44:46":
        continue
    n += 1; e_tot += int((d.get("tokens") or {}).get("entree") or 0)
    for k, v in d.items():
        cles[k] += 1
        if any(c in k.lower() for c in CONTENU) or isinstance(v, (dict, list)):
            if k == "outils" and isinstance(v, list): vals["nb_outils"][len(v)] += 1
            continue
        sv = str(v)
        if len(sv) <= 80 and k not in ("ts", "empreinte", "duree_ms", "id"):
            vals[k][sv] += 1
print("   %d appels, %d jetons d'entrée, %d en moyenne par appel" % (n, e_tot, e_tot // max(n, 1)))
print("   champs écrits par la porte : " + ", ".join(sorted(cles)))
for k, c in sorted(vals.items()):
    if len(c) <= 40:
        print("   %s : %s" % (k, ", ".join("%s (%d)" % (v, m) for v, m in c.most_common(5))))
PY
r "   (ce qui nomme l'appelant ci-dessus sert au lot suivant : nom forcé à la porte et contexte coupé ; la garde coupe déjà"
r "    tout bascule_quota au plafond du jour, donc ça ne peut plus vider la semaine)"

r ""
r "=== 5. FALCO (sonde garde_falco-alerte-vps) ==="
sed -n '1p' "$E/falco_bilan_vps.txt" 2>/dev/null | sed 's/^/   /' | tee -a "$S"
r "   cause des alertes : (a) vole/st2/verifier_st2.sh (preuve StackStorm) écrit une unité jetable dans ~/.config/systemd/user"
r "   à chaque essai ; (b) l'agent de l'hébergeur (qemu-ga, Hostinger) lance un test depuis /dev/shm ; (c) lectures de /etc/shadow"
r "   par Ansible en root que l'exception actuelle ne reconnaît pas. Toutes légitimes : chacune aura son exception Falco précise"
r "   (mécanisme officiel « exceptions »), posée par le lot root, avec ton sudo une seule fois."

r ""
r "=== 6. SONDES ET COMPTE ==="
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin); v=[e for e in d if e.get("results") and e["results"][-1].get("success")]; r=[e for e in d if e not in v]
print("   Sondes Gatus : %d vertes (en service) sur %d, %d rouges" % (len(v), len(d), len(r)))
for e in sorted(r, key=lambda e: e.get("key","")): print("   ROUGE %s" % e.get("key"))' 2>&1 | tee -a "$S"
r ""
r "LOT 10c terminé $(date '+%H:%M'). Résumé : $S ; journal complet : $L"
