# Étape 7a : remettre LiteLLM (5798) en service et poser le registre des modules sur le VPS.
#  a) lire pourquoi litellm-glm ne répond plus (état, journal, config identique à la sauvegarde ?)
#  b) le relancer une fois avec la config d'avant l'étape 6 et attendre jusqu'à 5 minutes une VRAIE réponse GLM
#  c) copier docs/REGISTRE_MODULES.md du dépôt vers ~/empire-ia/etat/registre_modules.md
E=~/empire-ia/etat; S="$E/diag_etape7a.txt"; : > "$S"; C=~/.cache/empire-ia-gitops
git -C "$C" fetch -q origin main; R=$(mktemp -d); git -C "$C" archive origin/main | tar -x -C "$R"
masque() { sed -E 's/((sk|pk|key|token|secret|password|passwd|authorization)[^ :=]*[ :="]+)[^ ",]{6,}/\1***/Ig'; }
U=litellm-glm.service; L=~/empire-ia/litellm-glm
{ echo "== a) état =="; systemctl --user is-active "$U"; systemctl --user show "$U" -p NRestarts -p Result -p ExecMainStatus -p ActiveEnterTimestamp
  echo "config = sauvegarde d'avant étape 6 : $(cmp -s $L/config.yaml $L/config.yaml.bak-20261215-etape6 && echo oui || echo NON)"
  echo "-- unité --"; systemctl --user cat "$U" 2>&1 | grep -vE '^#' | masque
  echo "-- journal (80 dernières lignes) --"; journalctl --user -u "$U" -n 80 --no-pager -o cat 2>&1 | cut -c1-240 | masque
  echo "-- ports --"; ss -ltnH 'sport = :5798' | wc -l; ss -ltnH 'sport = :5799' | wc -l
  echo "-- mémoire libre --"; free -m | head -2; } >> "$S" 2>&1
echo "== b) relance ==" >> "$S"
cmp -s $L/config.yaml $L/config.yaml.bak-20261215-etape6 || cp $L/config.yaml.bak-20261215-etape6 $L/config.yaml
systemctl --user reset-failed "$U" 2>/dev/null; systemctl --user restart "$U"; T0=$(date +%s)
for i in $(seq 1 60); do curl -sf -m 3 127.0.0.1:5798/health/liveliness >/dev/null && break; sleep 5; done
echo "vivant après $(( $(date +%s) - T0 )) s : $(curl -s -m 5 127.0.0.1:5798/health/liveliness)" >> "$S"
echo "état : $(systemctl --user is-active $U)" >> "$S"
journalctl --user -u "$U" --since "@$T0" --no-pager -o cat 2>&1 | grep -iE 'error|exception|traceback|killed|address already|uvicorn running|startup complete' | tail -25 | cut -c1-240 | masque >> "$S"
echo "== c) registre ==" >> "$S"
cp "$R/docs/REGISTRE_MODULES.md" ~/empire-ia/etat/registre_modules.md && echo "registre posé : $(grep -c '^| [0-9]' ~/empire-ia/etat/registre_modules.md) modules" >> "$S"
rm -rf -- "${R:?}"; tail -40 "$S"
