# Lot 9a (16/12) : aide, trouver la cause avant de toucher quoi que ce soit (méthode systematic-debugging, phase 1).
# Ce qu'on sait : la vérification de nuit (dailyaidecheck) a duré environ 10 h le 16/12 (108 min de processeur, 440 Mo).
# Hypothèse : aide vérifie beaucoup plus que les fichiers système (venvs, ~/.hermes, fichiers d'état qui changent sans
# cesse), et il tourne au ralenti (nice 19) sur un VPS chargé. Ce lot lit sa config, ses durées passées et la taille
# de ce qu'il surveille. Lecture seule, sans sudo : rien n'est changé. Ce qui demande root est signalé, pas forcé.
E=~/empire-ia/etat; S="$E/resume_lot9a.txt"; O="$E/lot9a_aide.txt"
echo "lot 9a lancé $(date -u +%FT%TZ) ; charge $(cut -d' ' -f1-3 /proc/loadavg)" > "$S"; : > "$O"
{
echo "== version : $(aide --version 2>&1 | head -1)"
echo "== /etc/default/aide (lignes actives)"; grep -vE '^\s*(#|$)' /etc/default/aide 2>&1 | head -30
echo "== fichiers de config"; ls -la /etc/aide/ /etc/aide/aide.conf.d 2>&1 | head -80
echo "== aide.conf (lignes actives)"; grep -vE '^\s*(#|$)' /etc/aide/aide.conf 2>&1 | head -80
echo "== chemins surveillés dans aide.conf.d (lignes qui commencent par / = ! )"
grep -hE '^\s*[/=!@]' /etc/aide/aide.conf.d/* 2>/dev/null | sed -E 's/\s+/ /g' | sort | uniq -c | sort -rn | head -60
echo "== lignes qui visent /home, /opt, /var, /srv, /root, /tmp"
grep -HnE '^\s*[=!]?/(home|opt|var|srv|root|tmp)\b' /etc/aide/aide.conf /etc/aide/aide.conf.d/* 2>/dev/null | head -60
echo "== minuterie et service"
systemctl cat dailyaidecheck.timer dailyaidecheck.service 2>&1 | grep -vE '^\s*#' | grep -vE '^\s*$' | head -40
systemctl show dailyaidecheck.service -p Nice,CPUWeight,CPUQuota,IOSchedulingClass,IOWeight,MemoryMax,ExecStart 2>&1 | cut -c1-200
systemctl list-timers --all --no-pager 2>/dev/null | grep -i aide
echo "== passages passés (journal : début, fin, processeur)"
journalctl -u dailyaidecheck.service --since "-14 days" -o short-iso --no-pager 2>&1 | grep -E 'Started|Finished|Deactivated|Consumed|Failed|-- No entries|Hint|not seeing' | tail -40
echo "== base et rapports"
ls -la /var/lib/aide /var/log/aide 2>&1 | head -20
echo "== nombre de fichiers sous les gros dossiers du VPS (rapide, à titre de taille)"
for d in /home/godadmin/empire-ia /home/godadmin/.hermes /home/godadmin/.local /home/godadmin/.cache /home/godadmin/.npm /usr /etc /var/lib /opt; do
  [ -d "$d" ] && printf '%9s  %s\n' "$(timeout 60 nice -n 19 find "$d" -xdev 2>/dev/null | wc -l)" "$d"
done
} > "$O" 2>&1
python3 - "$O" >> "$S" <<'PY'
import sys, re
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
print("version :", (re.search(r'== version : (.*)', t) or [None, '?'])[1])
d = re.findall(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[^ ]*) \S+ systemd\[1\]: (Started|Finished|dailyaidecheck\.service: Deactivated|dailyaidecheck\.service: Consumed)(.*)', t)
print("passages trouvés dans le journal :", sum(1 for x in d if x[1] == 'Started'))
for x in d[-12:]: print("  ", x[0][:19], x[1].replace('dailyaidecheck.service: ', ''), x[2][:110])
if 'No entries' in t or ('not seeing' in t): print("  journal non lisible sans droits (groupe adm) : durées à lire avec sudo")
print("lignes qui visent /home /opt /var /srv /root /tmp :")
for l in re.findall(r'^/etc/aide/[^\n]*:\d+:[^\n]*$', t, re.M)[:25]: print("  ", l[:160])
print("taille des dossiers :")
for l in re.findall(r'^\s*\d+  /\S+$', t, re.M): print("  ", l.strip())
print("base :", " ; ".join(l.strip()[:120] for l in re.findall(r'^.*aide\.db.*$', t, re.M)[:3]) or "non lisible")
PY
echo "détail complet : etat/lot9a_aide.txt" >> "$S"; echo "lot 9a fini $(date -u +%FT%TZ)" >> "$S"; cat "$S"
