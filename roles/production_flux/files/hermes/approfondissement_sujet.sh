#!/usr/bin/env bash
# Géré par Ansible (empire-ia-gitops, rôle production_flux). Ne pas modifier à la main : modifier le dépôt.
# approfondissement_sujet.sh : source du mode monitor officiel des tâches cron de Hermes (--monitor-script) pour la
# tâche approfondissement. Hermes compare l'empreinte de cette sortie d'un passage à l'autre : sortie identique =
# aucun appel de modèle ; sortie changée = le modèle se réveille avec le changement. Zéro appel de modèle ici.
# La sortie est stable (aucune heure) : la liste triée des sondes Gatus rouges et des cartes todo du plan-jour,
# soit exactement ce que la tâche approfondissement choisit d'analyser.
# Entrées surchargeables (essais) : SUJET_ROUGES SUJET_CARTES.
set -u
if [ "${SUJET_ROUGES+x}" = x ]; then ROUGES="$SUJET_ROUGES"
else
  ROUGES=$(curl -s -m5 http://127.0.0.1:8090/api/v1/endpoints/statuses 2>/dev/null | python3 -c '
import json,sys
d=json.load(sys.stdin)
print(" ".join(sorted(e["key"] for e in d if e.get("results") and not e["results"][-1].get("success",True))))' 2>/dev/null) \
    || ROUGES="(lecture Gatus impossible)"
fi
if [ "${SUJET_CARTES+x}" = x ]; then CARTES="$SUJET_CARTES"
else
  CARTES=$(timeout 12 hermes kanban --board plan-jour list 2>/dev/null | grep -E '\btodo\b' | tr -s ' \t' ' ' | sort) \
    || CARTES="(lecture kanban impossible)"
fi
echo "sondes rouges :"
for r in $ROUGES; do echo "- $r"; done | sort
echo "cartes todo du plan-jour :"
printf '%s\n' "$CARTES" | sed '/^$/d' | sort
