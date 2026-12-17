# Lot 10d (17/12) : la chaîne des Reels a un chef d'orchestre (Prefect, flux « reel ») et quelqu'un qui le lance chaque
# jour et répare ses étapes (Hermes, cron + kanban). Une sonde Gatus par étape. Pas de sudo : partie godadmin seulement,
# l'application automatique reste en pause. Chaque section dit quelle étape de la chaîne elle allume ou explique.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot10d.txt"; L="$E/lot10d_complet.log"; A="$E/a_juger"
F=~/empire-ia/prefect; FE="$E/flux_reel"
r() { echo "$*" | tee -a "$S"; }
echo "LOT 10d lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
if ! git -C "$G" cat-file -e origin/valide:roles/production_flux/files/flux_reel.py 2>/dev/null; then
  r "ARRÊT : la version vérifiée par GitHub n'a pas encore le flux « reel ». Rien touché. Relance dans 5 minutes."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide

r ""
r "=== 1. POSE (VPS et tour) : flux « reel », réserve de calcul, Hermes, contrôle des visages, appels répétés, plan, ton NON ==="
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps,tour \
    --tags production_flux,production_juge --skip-tags root 2>&1 ) >> "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | tee -a "$S"
grep -E '^(vps|tour) +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
grep -A3 '^fatal: ' "$L" | grep -oE '"(msg|stderr|stdout)": "[^"]{0,300}' | head -6 | sed 's/^/   détail : /' | tee -a "$S"

P="$(dirname "$(readlink -f ~/.local/bin/prefect)")/python"
r ""
r "=== 2. QUI LANCE QUOI, QUAND (personne n'attend toi ni Claude) ==="
r "   chaque jour 05:30 heure de Sherbrooke : Hermes, tâche « chaine-reel-lancer » (script, sans modèle) -> flux Prefect « reel »"
r "   toutes les 30 min : Hermes, tâche « chaine-reel-reparer » : script de surveillance ; le modèle ne se réveille que si les"
r "     étapes rouges changent ; il trouve la cause racine, ouvre « réparer reel-NN » au kanban et répare (sauf root, dépense,"
r "     suppression, envoi public : ceux-là viennent à toi)"
r "   pendant le flux : workers Prefect vps-1 et tour-1 reçoivent les étapes placées sur eux (règle « eau »)"
r "   publication 11:00, 14:00, 17:00 : seulement les Reels avec ton OUI (branchée au lot 22)"
~/.local/bin/hermes cron list 2>&1 | grep -iE -A4 'chaine-reel' | grep -iE 'chaine-reel|schedule|horaire|next|prochain|script|model|modèle' \
  | sed 's/^ */   hermes : /' | head -14 | tee -a "$S"
PREFECT_API_URL=http://127.0.0.1:4200/api "$P" - <<'PY' 2>&1 | tee -a "$S"
from prefect.client.orchestration import get_client
with get_client(sync_client=True) as c:
    for d in c.read_deployments():
        if d.name in ("vps", "tour", "portable", "commun"):
            print("   déploiement Prefect %s/%s -> pool %s, file %s" % (c.read_flow(d.flow_id).name, d.name, d.work_pool_name, d.work_queue_name))
    for pool in ("eau",):  # lot « eau » : un seul pool, une file par machine
        try:
            w = [x.name for x in c.read_workers_for_work_pool(pool) if str(getattr(x.status, "value", x.status)).upper() == "ONLINE"]
            print("   pool %s : workers en ligne %s" % (pool, ", ".join(w) or "AUCUN"))
        except Exception as e:
            print("   pool %s : %s" % (pool, type(e).__name__))
PY

r ""
r "=== 3. MODULES OFFICIELS DE CE LOT (dépôt, étoiles GitHub lues le 17/12) ==="
r "   Prefect PrefectHQ/prefect ★24 341 (chef d'orchestre) | Hermes Agent NousResearch/hermes-agent ★273 752 (lance, répare)"
r "   Gatus TwiN/gatus ★13 161 (une sonde par étape) | MediaPipe google-ai-edge/mediapipe ★38 203 (texte hors visages)"
r "   Langfuse langfuse/langfuse ★38 745 (appels répétés) | node_exporter prometheus/node_exporter ★14 053 (charge « eau »)"
r "   RunPod runpod-workers/worker-comfyui ★751 (GPU payant, OK de toi par lot) | Remotion remotion-dev/remotion ★79 966 (lot 13)"
r "   DSPy stanfordnlp/dspy ★39 562 + GEPA gepa-ai/gepa ★7 878 (lot 21) | SAM 2 facebookresearch/sam2 ★20 373 + MatAnyone 2"
r "   pq-yang/MatAnyone2 ★971 + ProPainter sczhou/ProPainter ★7 168 (lot 19) | agentgateway ★6 889 + NocoDB ★65 748 (rien de maison)"

r ""
r "=== 4. LA CHAÎNE TOURNE UNE PREMIÈRE FOIS, LANCÉE COMME HERMES LA LANCERA (une sonde par étape) ==="
AVANT=$(stat -c %Y "$FE/dernier.json" 2>/dev/null || echo 0)
bash ~/.hermes/scripts/chaine_reel_lancer.sh 2>&1 | sed 's/^/   /' | tee -a "$S"
for _ in $(seq 1 90); do [ "$(stat -c %Y "$FE/dernier.json" 2>/dev/null || echo 0)" -gt "$AVANT" ] && break; sleep 10; done
python3 - "$FE/dernier.json" "$AVANT" <<'PY' 2>&1 | tee -a "$S"
import json, os, sys
p, avant = sys.argv[1], int(sys.argv[2])
if not os.path.exists(p) or os.path.getmtime(p) <= avant:
    print("   PANNE : la chaîne n'a rien écrit en 15 min. Cause : journalctl --user -u 'chaine-reel-*' (lu au résumé suivant)"); sys.exit()
d = json.load(open(p))
print("   RESSOURCES (une seule réserve ; chaque étape va à la machine la moins chargée en %, la payante en dernier)")
for nom, x in sorted(d["ressources"].items()):
    etat = "EN SERVICE" if x.get("en_ligne") else "PAS EN SERVICE"
    ch = (" charge %.0f %%" % x["charge_pct"]) if x.get("charge_pct") is not None else ""
    print("   %-15s %-14s%s %s" % (nom, etat, ch, x.get("cause") or ", ".join(x.get("workers") or [])))
    if nom == "tour" and (x.get("gpu") or x.get("cause_gpu")):
        print("   %-15s GPU : %s" % ("", x.get("cause_gpu") or x.get("gpu")))
print("   ÉTAPES (ordre de fabrication d'un Reel ; le lot qui branche chacune est dans le plan)")
for e in d["etapes"]:
    print("   %2d %-12s %-14s lot %-3s %s | place : %s" % (e["n"], e["nom"], e["statut"], e["lot"], e["cause"], e["placement"]))
print("   BILAN : %d étapes sur %d en service ; Reel produit de bout en bout : %s" % (d["en_service"], d["total"], "oui" if d["reel_produit"] else "non"))
print("   dernier appel réussi de Claude (muscle texte, juge, DM) : %s" % d.get("claude_dernier_appel_reussi"))
PY

r ""
r "=== 5. LES 3 BLOCAGES DURS, CAUSE RACINE ==="
r "   1. nom « tour » vu du VPS (étapes cpu/gpu placées sur la tour) :"
ssh -G tour 2>/dev/null | grep -E '^(hostname|user|port) ' | tr '\n' ' ' | sed 's/^/      /' | tee -a "$S"; echo | tee -a "$S"
if ssh -o BatchMode=yes -o ConnectTimeout=10 tour true 2>/dev/null; then r "      ssh tour : code 0, la tour répond"; else r "      ssh tour : ÉCHEC (cause ci-dessus : nom réel et port)"; fi
r "   2. mémoire de la GTX 1050 pour SAM 2 et MatAnyone 2 : lue ci-dessus (section 4, ligne GPU de la tour). « suffit » seulement"
r "      après un vrai essai (lot 19), sinon RunPod après ton OK (pas de compte, rien dépensé)."
r "   3. texte des Reels jusqu'à lundi : Claude est revenu à 07:00 ; preuve, dernier appel réussi (section 4) et sondes :"
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
for e in json.load(sys.stdin):
    if e.get("key","").endswith(("heartbeat-ame","l49-proactivite","taches-lancees-jour","ghost-quota-semaine")):
        x=(e.get("results") or [{}])[-1]
        print("      %-28s %s %s" % (e.get("name"), "VERT" if x.get("success") else "ROUGE", (x.get("timestamp") or "")[:16]))' 2>&1 | tee -a "$S"
python3 - <<'PY' 2>&1 | tee -a "$S"
import json, os
j = os.path.expanduser("~/.hermes/cron/jobs.json")
for x in json.load(open(j)).get("jobs", []):
    if x.get("name") == "heartbeat-ame":
        print("      heartbeat-ame : dernier passage %s, erreur : %s" % (x.get("last_run_at") or x.get("last_run"), str(x.get("last_error") or "aucune")[:160]))
PY
r "      (Ghost X1 payant reste ton choix : rien de changé)"

r ""
r "=== 6. ÉTAPE 7 : TEXTE JAMAIS SUR UN VISAGE (ton NON du 17/12 sur Grace 16/12 REEL_2) ==="
VP=$(sed -n 's/^VISAGES_PYTHON=//p' ~/.config/empire-ia/visages.env 2>/dev/null)
R2=$(ls "$A"/*alwaysgraceblair_2026-12-16_REEL_2.mp4 2>/dev/null | head -1)
if [ -z "$VP" ]; then r "   MediaPipe : python introuvable sur le VPS (cause écrite dans ~/.config/empire-ia/visages.env)"
elif [ -z "$R2" ]; then r "   Reel 16/12 REEL_2 introuvable dans $A"
else
  "$VP" "$F/controle_visages.py" zones "$R2" 2>>"$L" | python3 -c '
import json,sys
d=json.load(sys.stdin); b=[v for x in d["par_image"] for v in x["visages"]]
print("   MediaPipe a lu %d images (2 par seconde), visage vu sur %d" % (d["images"], d["images_avec_visage"]))
if b: print("   visages entre %.0f %% et %.0f %% de la hauteur de l image" % (100*min(v[1] for v in b), 100*max(v[3] for v in b)))
z=d["bande_texte"]
print("   bande centrée libre pour le texte : " + ("de %.0f %% à %.0f %% de la hauteur" % (100*z[0],100*z[1]) if z else "AUCUNE (visages partout : le texte ira en haut ou en bas hors visage)"))
print("   -> Remotion (lot 13) pose le texte dans cette bande ; tout rendu dont le texte couvre un visage est refusé (sonde reel-texte-hors-visages)")' 2>&1 | tee -a "$S"
fi
grep -c "texte sur les visages" "$E/verdict_ocyan.json" 2>/dev/null | sed 's/^/   ton NON gardé dans verdict_ocyan.json (lignes) : /' | tee -a "$S"

r ""
r "=== 7. ÉTAPE 9 : COMPTEUR DU JUGE ==="
python3 - "$E/juge_fiabilite.json" <<'PY' 2>&1 | tee -a "$S"
import json, sys
d = json.load(open(sys.argv[1]))
print("   %s ; tes verdicts lus : %s %s ; d'accord : %s sur %s" % (d["statut"], d.get("n_ocyan"), d.get("n_ocyan_par_source"), d["n_accords"], d["n_verdicts"]))
for x in d.get("raisons", []): print("   encore rouge parce que : " + x)
PY

r ""
r "=== 8. SQUELETTE ET MUSCLES : APPELS AU MODÈLE VUS 2 FOIS OU PLUS EN 7 JOURS (chacun deviendra du code) ==="
python3 "$F/appels_repetes.py" >>"$L" 2>&1
head -25 "$E/appels_repetes.txt" 2>/dev/null | sed 's/^/   /' | tee -a "$S"

r ""
r "=== 9. QUI APPELLE ENCORE prod_reels.sh (vieux clips recyclés ; gardé sur le disque, le flux ne l'appelle pas) ==="
{ grep -rln 'prod_reels' ~/.config/systemd/user 2>/dev/null; crontab -l 2>/dev/null | grep -n prod_reels | sed 's/^/crontab:/';
  grep -o '"[^"]*prod_reels[^"]*"' ~/.hermes/cron/jobs.json 2>/dev/null | sed 's/^/hermes cron:/'; } | sed 's/^/   /' | tee -a "$S"
r "   (vide = personne ne l'appelle)"

r ""
r "=== 10. FICHIERS DU STUDIO EN CONTRADICTION AVEC TES DÉCISIONS (lecture seulement, lignes exactes) ==="
r "   Les fichiers actifs sont sur ton PC (ZONES\\Instagram) : le lot 10e les corrige par le worker du portable. Copies lisibles ici :"
D=(~/empire-ia/sources/or/ai-ugc ~/.hermes/skills ~/empire-ia/.claude ~/duet)
cherche() { grep -rnIi --exclude-dir={.git,node_modules,sauvegardes,_history} -E "$2" "${D[@]}" 2>/dev/null | cut -c1-220 | head -"$3" | sed "s|^$HOME/|   [$1] ~/|" | tee -a "$S"; }
cherche RVM 'RobustVideoMatting|\brvm(_|\b)|\bRVM\b' 15
cherche "1 Trial" '(1|un|one) trial (par|per|/) ?(jour|day)|trial par jour|max(imum)? 1 trial' 10
cherche "follow me first" 'follow me first' 10
cherche réalisme 'recette (de )?r[ée]alisme|realisme\.py|realism recipe|r[ée]alisme (obligatoire|mandatory)' 15
r "   ce plan prime sur ces lignes (etat/plan_production.md, section 6), lu d'abord par Hermes et chaque agent"

r ""
r "=== 11. LIEN LINKTWIN : sca_ref DANS LES FICHIERS GARDÉS (aucun lien ouvert : chaque visite compte un clic) ==="
grep -rhoIE --exclude-dir={.git,node_modules,sauvegardes} 'sca_ref=[A-Za-z0-9._-]+' ~/empire-ia ~/duet ~/.hermes 2>/dev/null | sort | uniq -c | sort -rn | head -10 | sed 's/^ */   vu /' | tee -a "$S"
grep -rlIE --exclude-dir={.git,node_modules,sauvegardes} 'sca_ref=' ~/empire-ia ~/duet ~/.hermes 2>/dev/null | head -10 | sed "s|^$HOME/|   dans ~/|" | tee -a "$S"
r "   plus d'une valeur ci-dessus = une redirection paie quelqu'un d'autre. La preuve sur le lien vivant demande ta clé API LinkTwin."

r ""
r "=== 12. SONDES ET COMPTE ==="
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin); v=[e for e in d if e.get("results") and e["results"][-1].get("success")]; r=[e for e in d if e not in v]
c=[e for e in d if e.get("group")=="chaine"]
print("   Sondes Gatus : %d vertes (en service) sur %d, %d rouges ; dont chaîne des Reels : %d sondes" % (len(v), len(d), len(r), len(c)))
for e in sorted(r, key=lambda e: e.get("key","")): print("   ROUGE %s" % e.get("key"))' 2>&1 | tee -a "$S"
r "   (les sondes reel-NN d'une étape pas encore branchée sont rouges sans alerte : ce n'est pas une panne, le plan dit quel lot l'allume)"
r ""
r "LOT 10d terminé $(date '+%H:%M'). Résumé : $S ; journal complet : $L"
