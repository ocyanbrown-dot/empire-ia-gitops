# Lot « eau » (17/12, Ocyan 13:22 UTC « donc l'eau en priorité ») : un seul pool Prefect « eau » pour toutes les machines,
# chacune au même % de sa capacité, VPS sous 25 %. Preuve toutes les 2 min dans etat/eau.txt et dans Gatus.
# Pas de sudo : partie godadmin seulement. Rien n'est arrêté ni supprimé : la section 5 mesure ce qui charge le VPS.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot_eau.txt"; L="$E/lot_eau_complet.log"; C="$E/eau_cause.txt"
r() { echo "$*" | tee -a "$S"; }
echo "LOT EAU lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
if ! git -C "$G" cat-file -e origin/valide:roles/eau/files/eau_mesure.py 2>/dev/null; then
  r "ARRÊT : la version vérifiée par GitHub n'a pas encore le rôle « eau ». Rien touché. Relance dans 5 minutes."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide

charge() {  # load1 / cœurs lu sur node_exporter (prometheus/node_exporter)
  curl -s -m 5 "$2" | awk -v n="$1" '/^node_load1 /{l=$2} /^node_cpu_seconds_total\{cpu="[0-9]+",mode="idle"\}/{c++}
    END{if(c) printf "   %-6s load1 %.2f sur %d cœurs = %.0f %% de sa capacité\n", n, l, c, 100*l/c; else print "   " n " : node_exporter illisible"}'; }
r ""
r "=== 1. AVANT : charge de chaque machine (node_exporter) ==="
{ charge vps http://100.64.0.1:9100/metrics; charge tour http://100.64.0.2:9100/metrics; } | tee -a "$S"

r ""
r "=== 2. POSE : pool Prefect « eau » (workers vps-1 limite 1, tour-1 limite 4), mesure de l'eau, sondes, Nomad en spread ==="
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps,tour \
    --tags prefect,production_flux,eau,gatus,nomad_jobs --skip-tags root 2>&1 ) >> "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | tee -a "$S"
grep -E '^(vps|tour) +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
grep -A3 '^fatal: ' "$L" | grep -oE '"(msg|stderr|stdout)": "[^"]{0,300}' | head -6 | sed 's/^/   détail : /' | tee -a "$S"

r ""
r "=== 3. PREFECT : un seul pool, une file par machine (le worker prend selon sa limite : VPS 1, tour 4) ==="
P="$(dirname "$(readlink -f ~/.local/bin/prefect)")/python"
sleep 20
PREFECT_API_URL=http://127.0.0.1:4200/api "$P" - <<'PY' 2>&1 | tee -a "$S"
from prefect.client.orchestration import get_client
with get_client(sync_client=True) as c:
    try:
        w = {x.name: str(getattr(x.status, "value", x.status)).upper() for x in c.read_workers_for_work_pool("eau")}
    except Exception as e:
        w = {}; print("   pool eau : %s" % type(e).__name__)
    for nom in ("vps-1", "tour-1"):
        print("   worker %-7s %s" % (nom, "EN SERVICE" if w.get(nom) == "ONLINE" else "PAS EN SERVICE (%s)" % (w.get(nom) or "absent")))
    for f in ("vps", "tour", "commun"):
        try:
            q = c.read_work_queue_by_name(f, work_pool_name="eau")
            print("   file  %-7s %s" % (f, "EN SERVICE" if str(getattr(q.status, "value", q.status)).upper() == "READY" else "PAS EN SERVICE (%s)" % q.status))
        except Exception as e:
            print("   file  %-7s PAS EN SERVICE (%s)" % (f, type(e).__name__))
    for d in c.read_deployments():
        if d.name in ("vps", "tour", "commun"):
            print("   déploiement %s/%s -> pool %s, file %s" % (c.read_flow(d.flow_id).name, d.name, d.work_pool_name, d.work_queue_name))
PY

r ""
r "=== 4. NOMAD : ordonnanceur ==="
nomad operator scheduler get-config -address=http://100.64.0.2:4646 2>&1 | grep -iE 'algorithm' | sed 's/^ */   /' | tee -a "$S"

r ""
r "=== 5. CE QUI CHARGE LE VPS, unité par unité (lecture seule, rien arrêté) -> etat/eau_cause.txt ==="
{
  echo "CAUSE DE LA CHARGE DU VPS, relevé $(date '+%d/%m %H:%M') (lecture seule)"
  echo "-- CPU par groupe systemd, 10 secondes (systemd-cgtop) --"
  T=$(systemd-cgtop -b -n 2 -d 5 -c --depth=6 2>&1)
  D=$(echo "$T" | awk '/^Control Group/{n++} n==2' | head -22)
  if [ -n "$D" ]; then echo "$D"; else echo "$T" | tail -22; fi
  echo "-- conteneurs Docker (docker stats) --"
  docker stats --no-stream --format '{{.CPUPerc}} CPU  {{.Name}}  mém {{.MemUsage}}' 2>&1 | sort -rn | head -12
  echo "-- conteneur G0DM0D3 (pas inscrit au registre des modules) --"
  for c in $(docker ps -a --format '{{.Names}}' 2>/dev/null | grep -i g0dm0d3); do
    docker inspect -f "   $c : image {{.Config.Image}}, créé {{.Created}}, redémarrage {{.HostConfig.RestartPolicy.Name}}, compose {{index .Config.Labels \"com.docker.compose.project.working_dir\"}}" "$c" 2>&1
    docker logs --tail 5 "$c" 2>&1 | cut -c1-200 | sed 's/^/      log : /'
  done
  echo "-- unités démarrées dans les 10 dernières minutes (minuteries maison) --"
  journalctl --user --since '-10min' -o cat 2>/dev/null | grep -oE '^Started .*' | sort | uniq -c | sort -rn | head -15
  echo "-- refus d'admission dans les 10 dernières minutes --"
  python3 - <<'PY'
import json, os, socket, time
from datetime import datetime
p = os.path.expanduser("~/empire-ia/etat/admission/%s/decisions.jsonl" % socket.gethostname())
n, dernier = 0, None
try:
    for l in open(p).readlines()[-5000:]:
        try:
            d = json.loads(l)
            t = datetime.fromisoformat(d["ts"]).timestamp()
        except (ValueError, KeyError, TypeError):
            continue
        if d.get("decision") == "refuse":
            dernier = d["ts"]
            if t > time.time() - 600:
                n += 1
    print("   %d refus en 10 min, dernier refus %s (admission.py ; chaque refus relance le dépileur via alarme-file-gelee)" % (n, dernier))
except OSError as e:
    print("   illisible : %s" % e)
PY
} > "$C" 2>&1
sed 's/^/   /' "$C" | head -70 | tee -a "$S"

r ""
r "=== 6. PREUVE DE L'EAU (etat/eau.txt, mesure toutes les 2 min) ==="
systemctl --user start empire-eau.service 2>&1 | sed 's/^/   /' | tee -a "$S"
sed 's/^/   /' "$E/eau.txt" 2>/dev/null | head -14 | tee -a "$S" || r "   eau.txt absent : journalctl --user -u empire-eau"

r ""
r "=== 7. SONDES GATUS DE L'EAU (2 min pour que Gatus relise sa config) ==="
sleep 130
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin)
noms=("prefect-worker-vps","prefect-worker-tour","prefect-file-commun","eau-vps-sous-25","eau-ecart")
vu=set()
for e in d:
    if e.get("name") in noms:
        vu.add(e["name"]); x=(e.get("results") or [{}])[-1]
        print("   %-22s %s" % (e["name"], "EN SERVICE (vert)" if x.get("success") else "PAS EN SERVICE (rouge)"))
for n in noms:
    if n not in vu: print("   %-22s PAS EN SERVICE (sonde pas encore lue par Gatus)" % n)
v=[e for e in d if e.get("results") and e["results"][-1].get("success")]
print("   Sondes Gatus : %d vertes sur %d" % (len(v), len(d)))' 2>&1 | tee -a "$S"
r ""
r "LOT EAU terminé $(date '+%H:%M'). Résumé : $S ; cause de la charge : $C ; journal complet : $L"
