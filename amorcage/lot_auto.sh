# Lot « auto » (17/12, Ocyan 13:20 UTC « l'installation complète de tous les modules AU COMPLET », 13:53 « est-ce que
# l'auto construction, l'auto guérison et l'auto eau est enclenché? »). Pas de sudo. Rien n'est arrêté ni supprimé.
# 1. nomme ce qui mange le CPU du VPS et de la tour (top, 5 secondes) ; 2. remet ansible-pull en automatique (toutes les
# 30 min) avec le compte des modules après chaque passage ; 3. premier compte.
E=~/empire-ia/etat; G=~/.cache/empire-ia-gitops; S="$E/resume_lot_auto.txt"; L="$E/lot_auto_complet.log"; T="$E/eau_top.txt"
r() { echo "$*" | tee -a "$S"; }
echo "LOT AUTO lancé $(date '+%d/%m %H:%M') heure de Sherbrooke" | tee "$S"; : > "$L"
git -C "$G" fetch -q origin +refs/heads/valide:refs/remotes/origin/valide +refs/heads/main:refs/remotes/origin/main
if ! git -C "$G" cat-file -e origin/valide:roles/ansible_pull/files/compte_modules.py 2>/dev/null; then
  r "ARRÊT : la version vérifiée par GitHub n'a pas encore le compte des modules. Rien touché. Relance dans 5 minutes."; exit 1; fi
git -C "$G" checkout -q --detach origin/valide

r ""
r "=== 1. CE QUI MANGE LE CPU (top sur 5 secondes, lecture seule) -> etat/eau_top.txt ==="
TOP='top -b -n 2 -d 5 -o %CPU -w 220 | awk "/^top -/{n++} n==2" | sed -n "1,5p;7,32p"'
{ echo "== VPS $(date '+%H:%M:%S') =="; bash -c "$TOP"; echo; echo "== TOUR =="; ssh -o BatchMode=yes -o ConnectTimeout=10 tour "$TOP"; } > "$T" 2>&1
sed 's/^/   /' "$T" | cut -c1-200 | tee -a "$S"

r ""
r "=== 2. ANSIBLE-PULL EN AUTOMATIQUE (toutes les 30 min, Nice 19, 20 % de CPU au plus ; compte après chaque passage) ==="
( cd "$G" && ANSIBLE_LOG_PATH="$E/ansible.log" ~/.local/bin/ansible-playbook -i inventory/hosts.yml site.yml --limit vps \
    --tags gitops --skip-tags root 2>&1 ) >> "$L"
awk '/^TASK \[/{t=$0; sub(/^TASK \[/,"",t); sub(/\] \**$/,"",t)} /^changed: /{print "   CHANGÉ  " t} /^fatal: /{print "   ÉCHEC   " t}' "$L" | awk '!vu[$0]++' | tee -a "$S"
grep -E '^vps +: ok=' "$L" | tr -s ' ' | sed 's/^/   /' | tee -a "$S"
systemctl --user start --no-block empire-gitops.service 2>&1 | sed 's/^/   /' | tee -a "$S"
r "   minuterie : $(systemctl --user is-enabled empire-gitops.timer 2>&1), $(systemctl --user is-active empire-gitops.timer 2>&1) ; premier passage lancé maintenant"
systemctl --user list-timers empire-gitops.timer --no-pager 2>&1 | sed -n 2p | sed 's/^/   prochain : /' | tee -a "$S"

r ""
r "=== 3. COMPTE DES MODULES MAINTENANT (avant le premier passage ; refait après chaque passage) ==="
/usr/bin/python3 ~/.local/libexec/empire-ia/compte_modules.py 2>&1 | sed 's/^/   /' | tee -a "$S"
grep -E '^(PAS EN SERVICE|[0-9]+ EN SERVICE)' "$E/compte_modules.txt" 2>/dev/null | cut -c1-200 | sed 's/^/   /' | tee -a "$S"

r ""
r "LOT AUTO terminé $(date '+%H:%M'). Résumé : $S ; top : $T ; compte complet : $E/compte_modules.txt"
