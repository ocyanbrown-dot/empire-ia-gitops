#!/bin/sh
# veiller_unites.sh — actionneur INDÉPENDANT DU CERVEAU (boucle MAPE-K, étape Execute).
#
# Le moteur d'actionneurs (règle empire.remediation -> remedier_unite) est prouvé (1717 restarts « succeeded »),
# mais son seul déclencheur était Hermès (gestes NATS empire.gestes.>). Hermès dormant -> moteur dormant.
# Ce script est lancé par la règle empire.veille_unites (core.st2.IntervalTimer, st2timersengine, toutes les 5 min) :
# il tourne SANS le cerveau.
#
# Il fait deux choses :
#   1. MONITOR (toujours) : liste les unités systemd --user du VPS en état « failed » (plantées) et les expose dans
#      le textfile node_exporter -> Prometheus les voit enfin (aujourd'hui elles sont invisibles de toute la ruche).
#   2. EXECUTE (borné) : reset-failed + restart UNIQUEMENT les unités de la liste d'autorisation reçue en $1.
#
# SÛRETÉ (invariant vérifié live) : une pause VOULUE est « inactive/dead », jamais « failed ». En ne touchant que
# les unités « failed » ET sur liste d'autorisation, on ne réveille JAMAIS une pause voulue et on ne pilote aucune
# unité hors liste. Liste vide = observe seulement. Une unité qui replante (échec non transitoire : script manquant,
# mauvais drapeau…) est exposée mais on ne boucle pas dessus — à régler à la racine, pas par restart en boucle.
set -u
LISTE="${1:-}"   # liste d'autorisation : unités .service séparées par des espaces
# Dossier textfile node_exporter du VPS ; surchargeable par l'environnement pour les tests.
TF="${VEILLEUR_TEXTFILE:-/var/lib/prometheus/node-exporter/empire_veilleur_unites.prom}"
TMP="$(mktemp 2>/dev/null || echo "/tmp/veilleur_unites.$$")"
ts=$(date +%s)

# 1. MONITOR : unités --user en état failed (plantées).
FAILED=$(systemctl --user list-units --state=failed --type=service --no-legend --plain 2>/dev/null | awk '{print $1}')

remediees=0
hors_liste=0
echecs=0

{
  echo "# HELP empire_veilleur_unites_horodatage Dernier passage du veilleur d'unites (secondes Unix)."
  echo "# TYPE empire_veilleur_unites_horodatage gauge"
  echo "empire_veilleur_unites_horodatage $ts"
  echo "# HELP empire_unite_user_echec Unite systemd --user du VPS en etat failed (1). arme=1 si sur liste d'autorisation."
  echo "# TYPE empire_unite_user_echec gauge"
} > "$TMP"

for u in $FAILED; do
  arme=0
  case " $LISTE " in *" $u "*) arme=1 ;; esac
  echo "empire_unite_user_echec{unite=\"$u\",arme=\"$arme\"} 1" >> "$TMP"
  if [ "$arme" = 1 ]; then
    systemctl --user reset-failed "$u" 2>/dev/null
    if systemctl --user restart "$u" 2>/dev/null; then
      remediees=$((remediees + 1))
      echo "VEILLEUR remediee: $u"
    else
      echecs=$((echecs + 1))
      echo "VEILLEUR echec remediation: $u (cause non transitoire ? a regler a la racine, pas de restart en boucle)"
    fi
  else
    hors_liste=$((hors_liste + 1))
    echo "VEILLEUR detectee hors liste (NON touchee): $u"
  fi
done

{
  echo "# HELP empire_veilleur_unites_remediees Unites remediees (reset-failed+restart reussi) au dernier passage."
  echo "# TYPE empire_veilleur_unites_remediees gauge"
  echo "empire_veilleur_unites_remediees $remediees"
  echo "# HELP empire_veilleur_unites_hors_liste Unites failed detectees hors liste d'autorisation (exposees, non touchees)."
  echo "# TYPE empire_veilleur_unites_hors_liste gauge"
  echo "empire_veilleur_unites_hors_liste $hors_liste"
  echo "# HELP empire_veilleur_unites_echecs Unites armees dont le restart a echoue (cause non transitoire)."
  echo "# TYPE empire_veilleur_unites_echecs gauge"
  echo "empire_veilleur_unites_echecs $echecs"
} >> "$TMP"

# Écriture atomique, best-effort : si le dossier textfile n'est pas accessible en écriture, ne pas faire échouer
# la remédiation (le relevé st2 reste la preuve du passage).
if mv "$TMP" "$TF" 2>/dev/null; then
  :
else
  rm -f "$TMP" 2>/dev/null
  echo "VEILLEUR textfile non ecrit ($TF) — remediation tout de meme effectuee"
fi

nb=$(printf '%s\n' $FAILED | grep -c . 2>/dev/null || echo 0)
echo "VEILLEUR bilan: failed=$nb remediees=$remediees hors_liste=$hors_liste echecs=$echecs"
exit 0
