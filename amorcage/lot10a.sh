# Lot 10a (17/12) : retour aux blocs collés. Ocyan 01:25 UTC « je veux recommencer à coller les blocs dans le terminal.
# comme aujourd'hui. je dois savoir tout ce qui se passe. et qu'est-ce qui est implémenté ».
# Ce bloc : 1) met en PAUSE l'application automatique (minuteries ansible-pull et root du VPS et de la tour arrêtées
# et désactivées, rien d'effacé) ; 2) affiche tout ce que l'application automatique a posé depuis le lot 9b4 ;
# 3) affiche l'état réel : sondes Gatus, bascule GLM, garde, quota Ghost, bilan de 07:00. Sudo une fois (minuteries root).
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot10a.txt"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main 2>/dev/null
APPLIQUE=$(git -C "$G" rev-parse --short HEAD)
echo "LOT 10a lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"
r() { echo "$*" | tee -a "$S"; }
r ""
r "=== 1. PAUSE DE L'APPLICATION AUTOMATIQUE ==="
trap 'rm -f /dev/shm/empire-lot10a-sudo /dev/shm/empire-lot10a-sudo-tour' EXIT
umask 077
read -rs -p "Mot de passe sudo de godadmin (demandé une seule fois) : " MDP; echo
printf '%s\n' "$MDP" > /dev/shm/empire-lot10a-sudo
cp /dev/shm/empire-lot10a-sudo /dev/shm/empire-lot10a-sudo-tour
if ! ssh -o BatchMode=yes tour "sudo -S -p '' -v" < /dev/shm/empire-lot10a-sudo 2>/dev/null; then
  read -rs -p "Sur la tour le mot de passe sudo est différent. Mot de passe sudo de la tour : " MDP; echo
  printf '%s\n' "$MDP" > /dev/shm/empire-lot10a-sudo-tour
fi
unset MDP; umask 022
systemctl --user disable --now empire-gitops.timer 2>/dev/null
r "VPS  ansible-pull (godadmin) : $(systemctl --user is-active empire-gitops.timer 2>/dev/null), $(systemctl --user is-enabled empire-gitops.timer 2>/dev/null)"
if sudo -S -p '' systemctl disable --now empire-gitops-racine.timer < /dev/shm/empire-lot10a-sudo 2>/dev/null; then
  r "VPS  passage root           : $(systemctl is-active empire-gitops-racine.timer), $(systemctl is-enabled empire-gitops-racine.timer 2>/dev/null)"
else r "VPS  passage root           : mot de passe refusé, minuterie root encore active"; fi
r "tour ansible-pull (godadmin) : $(ssh -o BatchMode=yes -o ConnectTimeout=8 tour 'systemctl --user disable --now empire-gitops.timer 2>/dev/null; echo $(systemctl --user is-active empire-gitops.timer), $(systemctl --user is-enabled empire-gitops.timer)' 2>/dev/null || echo 'tour injoignable')"
r "tour passage root           : $(ssh -o BatchMode=yes -o ConnectTimeout=8 tour "sudo -S -p '' systemctl disable --now empire-gitops-racine.timer 2>/dev/null; echo \$(systemctl is-active empire-gitops-racine.timer), \$(systemctl is-enabled empire-gitops-racine.timer 2>/dev/null)" < /dev/shm/empire-lot10a-sudo-tour 2>/dev/null || echo 'tour injoignable')"
r "Rien n'est effacé : les unités restent, le dépôt les garde en pause. Plus rien ne s'applique sans un bloc collé ici."
r ""
r "=== 2. CE QUE L'APPLICATION AUTOMATIQUE A POSÉ DEPUIS LE LOT 9b4 ==="
r "Dernière version appliquée sur ce VPS : $APPLIQUE ($(git -C "$G" log -1 --format='%cd' --date=format:'%d/%m %H:%M' HEAD))"
r "Passages ansible-pull depuis hier 23 h (heure UTC) :"
grep -aE '^Starting Ansible Pull at|^(vps|tour) +: ok=' "$E/ansible-pull.log" 2>/dev/null | tail -24 | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
r "Changements posés, du plus ancien au plus récent (une ligne par changement) :"
git -C "$G" log --reverse --format='   %h %cd  %s' --date=format:'%d/%m %H:%M' 23eae8a.."$APPLIQUE" 2>/dev/null | tee -a "$S"
r "Prêts dans le dépôt mais PAS encore appliqués ici (le prochain bloc les posera) :"
git -C "$G" log --reverse --format='   %h  %s' "$APPLIQUE"..origin/valide 2>/dev/null | tee -a "$S"
r "Tâches en échec au dernier passage :"
awk '/Starting Ansible Pull/{b=""} {b=b"\n"$0} END{print b}' "$E/ansible-pull.log" 2>/dev/null | grep -aE '^fatal|^failed|modules en échec|Modules en échec' | cut -c1-220 | sed 's/^/   ! /' | tee -a "$S"
r ""
r "=== 3. ÉTAT RÉEL MAINTENANT ==="
curl -s -m 10 'http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000' | python3 -c '
import json,sys
d=json.load(sys.stdin); v=[e for e in d if e.get("results") and e["results"][-1].get("success")]; r=[e for e in d if e not in v]
print("Sondes Gatus : %d vertes sur %d, %d rouges" % (len(v), len(d), len(r)))
for e in sorted(r, key=lambda e: e["key"]):
    er=(e.get("results") or [{}])[-1].get("errors") or [""]
    print("   ROUGE %-34s %s" % (e["key"], er[0][:110]))' 2>&1 | tee -a "$S"
for f in bascule_glm.json garde_glm_coupure.json ghost_quota.json; do
  r "$f : $(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print({k:d[k] for k in ("actif","motif","reset_a_la_pose","coupe","raisons","semaine","code","erreur") if k in d})' "$E/$f" 2>/dev/null || echo 'pas encore écrit')"
done
for f in essai_bascule_7h.txt essai_garde_glm.txt; do r "$f : $(grep -h '^VERDICT' "$E/$f" 2>/dev/null || echo 'pas encore écrit')"; done
r ""
r "--- Bilan de 07:00 (etat/pret_7h.txt) ---"
cat "$E/pret_7h.txt" 2>/dev/null | tee -a "$S" || r "pas encore écrit"
r ""
r "LOT 10a terminé $(date '+%H:%M'). Résumé gardé dans $S"
