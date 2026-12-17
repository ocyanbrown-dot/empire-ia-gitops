# Lot 10b (17/12) : pose la réparation GLM que la pause du lot 10a a arrêtée avant le passage de 01:30 UTC.
# Sans ce bloc, l'ancienne bascule reste sur GLM après 07:00 alors que GLM est vide jusqu'à lundi : rien ne sortirait.
# Pas de sudo : seulement la partie godadmin (comme ansible-pull), la minuterie automatique reste en pause.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot10b.txt"; L="$E/lot10b_complet.log"
r() { echo "$*" | tee -a "$S"; }
echo "LOT 10b lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"
git -C "$G" fetch -q --unshallow origin 2>/dev/null
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
if ! git -C "$G" merge-base --is-ancestor 929cb53 origin/valide 2>/dev/null; then
  r "ARRÊT : la version vérifiée par GitHub n'a pas encore la réparation GLM. Rien touché. Relance dans 5 minutes."; exit 1; fi
AVANT=$(git -C "$G" rev-parse --short HEAD)
r ""
r "=== 1. CE QUI ÉTAIT DÉJÀ POSÉ DEPUIS LE LOT 9b4 (correction du lot 10a, qui n'a rien listé) ==="
git -C "$G" log --reverse --format='   %h %cd  %s' --date=format:'%d/%m %H:%M' 23eae8a.."$AVANT" | tee -a "$S"
r ""
r "=== 2. CE QUE CE BLOC POSE MAINTENANT ==="
git -C "$G" log --reverse --format='   %h  %s' "$AVANT"..origin/valide | tee -a "$S"
r "   en clair :"
r "   - bascule GLM : se pose seulement sur une lecture live et datée du quota Claude, retombe seule au reset (07:00) ;"
r "   - garde GLM : compte chaque minute les mêmes appels que la porte ; au plafond du jour ou à 95 % de la semaine Ghost,"
r "     coupure nette de bascule_quota et alerte sur ton iPhone ; un essai envoie UNE alerte titrée « ESSAI (rien à faire) » ;"
r "   - quota Ghost en direct dans Gatus (ghost-quota-semaine), alertes à 80 % et 95 % ;"
r "   - relevé de ce qui a consommé GLM, relevé de la chaîne des Reels, bilan de 07:00."
git -C "$G" checkout -q --detach origin/valide
r ""
r "=== 3. APPLICATION (VPS et tour, partie godadmin), tâche par tâche ==="
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps,tour --skip-tags root,gitops 2>&1 ) > "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | tee -a "$S"
grep -E '^(vps|tour) +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
grep -aE '^fatal' -A2 "$L" | cut -c1-240 | head -12 | sed 's/^/   ! /' | tee -a "$S"
systemctl --user disable --now empire-gitops.timer 2>/dev/null
r "   application automatique : $(systemctl --user is-active empire-gitops.timer 2>/dev/null), toujours en pause"
r ""
r "=== 4. PREUVES ==="
r "--- essai à blanc de la bascule ---"; cat "$E/essai_bascule_7h.txt" 2>/dev/null | tee -a "$S" || r "pas écrit"
r "--- drapeau maintenant ---"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); [print("   %s : %s" % (k, d.get(k))) for k in ("actif","motif","lecture","reset_a_la_pose","fiche_bascule_quota")]' "$E/bascule_glm.json" 2>&1 | tee -a "$S"
r "--- essai synthétique de la garde ---"; cat "$E/essai_garde_glm.txt" 2>/dev/null | tee -a "$S" || r "pas écrit"
r "--- garde maintenant ---"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("   coupée : %s  %s" % (d.get("coupe"), "; ".join(d.get("raisons") or [])))' "$E/garde_glm_coupure.json" 2>&1 | tee -a "$S"
r "--- quota Ghost en direct ---"
python3 -c '
import json,sys; d=json.load(open(sys.argv[1]))
if d.get("semaine"): print("   semaine : %s %% (reset %s), lu %s" % (d["semaine"]["pct"], d["semaine"].get("reset"), d["maj"]))
else: print("   PAS LISIBLE : code %s %s ; clés vues %s" % (d.get("code"), (d.get("erreur") or "")[:200], d.get("cles")))
for f in d.get("fenetres") or []: print("   fenêtre %s : %s %%" % (f["fenetre"], f["pct"]))' "$E/ghost_quota.json" 2>&1 | tee -a "$S"
r "--- ce qui a consommé GLM cette semaine (début) ---"; head -40 "$E/glm_consommation_semaine.txt" 2>/dev/null | tee -a "$S"
r ""
r "=== 5. HERMES À 07:00 ==="
# La pause arrête aussi le passage de 07:00 qui remettait Hermes sur Claude : une seule relance prévue, visible ici.
systemctl --user stop empire-hermes-retour.timer 2>/dev/null
systemd-run --user --unit=empire-hermes-retour --on-calendar='2026-12-17 07:02:00 America/Toronto' \
  /bin/sh -c "cd $G && ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps --tags hermes --skip-tags root > $E/hermes_retour_7h.txt 2>&1" >/dev/null 2>&1 \
  && r "   prévu UNE fois à 07:02 : Hermes relit la bascule et repasse sur Claude si le drapeau est tombé (résultat : etat/hermes_retour_7h.txt)" \
  || r "   ÉCHEC de la relance prévue de 07:02 : il faudra coller un bloc à 07:00"
r ""
r "=== 6. SONDES ROUGES ET COMPTE ==="
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin); v=[e for e in d if e.get("results") and e["results"][-1].get("success")]; r=[e for e in d if e not in v]
print("   Sondes Gatus : %d vertes (en service) sur %d, %d rouges (pas en service)" % (len(v), len(d), len(r)))
for e in sorted(r, key=lambda e: e["key"]):
    er=(e.get("results") or [{}])[-1].get("errors") or [""]
    print("   ROUGE %-38s %s" % (e["key"], er[0][:110]))' 2>&1 | tee -a "$S"
r ""
r "--- Bilan de 07:00 ---"; cat "$E/pret_7h.txt" 2>/dev/null | tee -a "$S"
r ""
r "LOT 10b terminé $(date '+%H:%M'). Résumé : $S ; journal complet : $L"
