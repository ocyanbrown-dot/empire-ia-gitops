# Bloc « reprise autonome » (17/12, Ocyan 14:25 UTC « je veux que la reprise autonome soit enclenchée. gitops et
# ansible-pull en full autonome »). Le dernier bloc à coller : après lui, chaque commit vert sur main s'applique seul.
# 1. nomme ce qui mange le CPU (top 5 s, VPS + tour) ; 2. un passage complet du dépôt sur le VPS et la tour (remet aussi
# les unités du dépôt que le lot zéro maison avait arrêtées : empire-eau, models-dev, empire-preuves, empire-garde-ghost) ;
# 3. ansible-pull automatique toutes les 30 min ; 4. LE SEUL sudo : la minuterie root (plays root) sur VPS + tour ;
# 5. vrai compte par niveaux + ntfy. Rien n'est supprimé.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_reprise.txt"; L="$E/reprise_complet.log"; T="$E/eau_top.txt"
r() { echo "$*" | tee -a "$S"; }
echo "REPRISE AUTONOME lancée $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"

r ""
r "=== 0. VERSION VÉRIFIÉE PAR GITHUB (branche valide : lint + Molecule verts) ==="
for i in $(seq 1 40); do
  git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
  git -C "$G" cat-file -e origin/valide:amorcage/reprise.sh 2>/dev/null && break
  [ "$i" = 1 ] && r "   la dernière version passe encore les barrières GitHub ; j'attends (30 s par essai, 20 min au plus)"
  sleep 30
done
if ! git -C "$G" cat-file -e origin/valide:amorcage/reprise.sh 2>/dev/null; then
  r "   ARRÊT : la version n'est pas encore validée après 20 min. Rien touché."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide
r "   version appliquée : $(git -C "$G" log -1 --format='%h %s' | cut -c1-120)"

r ""
r "=== 1. CE QUI MANGE LE CPU (top sur 5 secondes, lecture seule) -> etat/eau_top.txt ==="
TOP='top -b -n 2 -d 5 -o %CPU -w 220 | awk "/^top -/{n++} n==2" | sed -n "1,5p;7,25p"'
{ echo "== VPS $(date '+%H:%M:%S') =="; bash -c "$TOP"; echo; echo "== TOUR =="; ssh -o BatchMode=yes -o ConnectTimeout=10 tour "$TOP"; } > "$T" 2>&1
sed 's/^/   /' "$T" | cut -c1-160 | tee -a "$S"

r ""
r "=== 2. PASSAGE COMPLET DU DÉPÔT SUR LE VPS ET LA TOUR (sans sudo ; ce que la minuterie fera seule toutes les 30 min) ==="
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" nice -n 10 ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml \
    --limit vps,tour --skip-tags root 2>&1 ) >> "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | head -60 | tee -a "$S"
grep -E '^(vps|tour) +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
for u in empire-eau.timer models-dev.timer empire-preuves.timer empire-garde-ghost.timer; do
  r "   $u : $(systemctl --user is-enabled "$u" 2>&1), $(systemctl --user is-active "$u" 2>&1)"; done

r ""
r "=== 3. ANSIBLE-PULL AUTOMATIQUE (toutes les 30 min ; chaque commit vert sur main s'applique seul) ==="
systemctl --user enable --now empire-gitops.timer 2>&1 | sed 's/^/   /' | tee -a "$S"
r "   empire-gitops.timer : $(systemctl --user is-enabled empire-gitops.timer 2>&1), $(systemctl --user is-active empire-gitops.timer 2>&1)"
systemctl --user list-timers empire-gitops.timer --no-pager 2>&1 | sed -n 2p | cut -c1-120 | sed 's/^/   prochain : /' | tee -a "$S"

r ""
r "=== 4. LE SEUL SUDO : minuterie root sur le VPS et la tour (plays root appliqués seuls ensuite, sondes racine-vps et racine-tour) ==="
r "   tape ton mot de passe sudo à l'invite « BECOME password » (un seul, pour les deux machines)"
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml \
    --limit vps,tour --tags gitops_racine -K 2>&1 ) | tee -a "$L" | grep -E 'BECOME|^(vps|tour) +: ok=|^fatal' | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
r "   minuterie root VPS : $(systemctl is-enabled empire-gitops-racine.timer 2>&1), $(systemctl is-active empire-gitops-racine.timer 2>&1)"
r "   minuterie root tour : $(ssh -o BatchMode=yes -o ConnectTimeout=10 tour 'echo $(systemctl is-enabled empire-gitops-racine.timer 2>&1), $(systemctl is-active empire-gitops-racine.timer 2>&1)' 2>&1)"

r ""
r "=== 5. VRAI COMPTE (définition d'Ocyan du 17/12 : EN SERVICE = SLO tenu, mesuré par un vérificateur indépendant) ==="
# Niveaux des modules : lus dans Prometheus par garde_derive.txt (compte_modules.py retiré le 19/12).
grep -A6 '^Niveaux des modules' "$E/garde_derive.txt" 2>/dev/null | cut -c1-200 | sed 's/^/   /' | tee -a "$S"
sed -n '1,8p' "$E/eau.txt" 2>/dev/null | sed 's/^/   eau : /' | tee -a "$S"

r ""
r "REPRISE terminée $(date '+%H:%M'). Plus de bloc à coller sauf un futur sudo. Résumé : $S ; journal : $L"
