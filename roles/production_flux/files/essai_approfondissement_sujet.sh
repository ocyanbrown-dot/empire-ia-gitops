#!/usr/bin/env bash
# Essai de la source monitor de approfondissement (squelette 17/12), lancé par ci/verifs.sh : sortie stable tant que
# rien ne change (aucun appel de modèle), sortie différente dès qu'une sonde rouge ou une carte todo change.
set -u
S="$(dirname "$0")/hermes/approfondissement_sujet.sh"; KO=0
s(){ SUJET_ROUGES="$1" SUJET_CARTES="$2" bash "$S" | sha256sum | cut -d' ' -f1; }
a=$(s "b a" "c1 todo 17/12 09:00 | x"); sleep 1; b=$(s "a b" "c1 todo 17/12 09:00 | x")
[ "$a" = "$b" ] && echo "OK   meme_etat_meme_empreinte (ordre et heure sans effet)" || { echo "FAUX meme etat, empreinte differente"; KO=1; }
c=$(s "a b c" "c1 todo 17/12 09:00 | x")
[ "$a" != "$c" ] && echo "OK   nouvelle_sonde_rouge_reveille" || { echo "FAUX nouvelle sonde rouge sans reveil"; KO=1; }
d=$(s "a b" "c1 todo 17/12 09:00 | x
c2 todo 17/12 10:00 | y")
[ "$a" != "$d" ] && echo "OK   nouvelle_carte_reveille" || { echo "FAUX nouvelle carte sans reveil"; KO=1; }
e=$(s "" ""); f=$(s "" "")
[ "$e" = "$f" ] && echo "OK   rien_de_rouge_silence" || { echo "FAUX rien de rouge, empreinte instable"; KO=1; }
grep -qiE 'claude +-p|claude-tache +lancer|hermes +chat|:5798|:5799|anthropic|openai|date ' "$S" && { echo "FAUX la source appelle un modèle ou lit l'heure"; KO=1; }
[ $KO = 0 ] && echo SUJET_OK; exit $KO
