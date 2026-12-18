#!/usr/bin/env bash
# Essai du filtre de réveil de heartbeat-ame (squelette 17/12), lancé par ci/verifs.sh : réveil seulement sur un
# changement (nouvelle unité en échec, file qui se vide, nouvelle sonde rouge, carte en retard, 3 h, nouveau jour).
set -u
G="$(dirname "$0")/hermes/gate_heartbeat.sh"; T=$(mktemp -d); KO=0
N=$(date -d "2026-12-17 13:00" +%s)
g(){ GATE_ETAT=$T/e.json GATE_NOW=$1 GATE_ACTIFS=$2 GATE_ROUGES="$3" GATE_FAILED=$4 GATE_RETARD=${5:-0} bash "$G" | tail -1; }
while read -r t actifs rouges failed attendu retard nom; do
  o=$(g $((N+t)) "$actifs" "${rouges//,/ }" "$failed" "${retard:-0}")
  case "$o" in *"\"wakeAgent\": $attendu"*) echo "OK   $nom";; *) echo "FAUX $nom : $o"; KO=1;; esac
done <<'CAS'
0 0 a 0 true 0 premier_passage_du_jour
1800 0 a 0 false 0 rien_de_nouveau_file_vide_stable
3600 0 a 2 true 0 deux_unites_passent_en_echec
5400 0 a 2 false 0 memes_unites_en_echec
7200 0 a 1 false 0 une_unite_reparee
9000 0 a 3 true 0 nouvelle_unite_en_echec
10800 1 a 3 false 0 une_tache_demarre
12600 0 a 3 true 0 la_file_se_vide
14400 0 a,b 3 true 0 nouvelle_sonde_rouge
16200 0 a,b 3 true 1 carte_en_retard
18000 0 a,b 3 false 1 meme_carte_toujours_en_retard
18900 0 a,b 3 true 2 une_carte_de_plus_en_retard
19800 0 a 3 false 0 sonde_redevenue_verte
30600 0 a 3 true 0 trois_heures_sans_reveil
CAS
grep -qiE 'claude +-p|claude-tache +lancer|hermes +chat|:5798|:5799|anthropic|openai' "$G" && { echo "FAUX le filtre appelle un modèle"; KO=1; }
rm -rf "$T"; [ $KO = 0 ] && echo GATE_OK; exit $KO
