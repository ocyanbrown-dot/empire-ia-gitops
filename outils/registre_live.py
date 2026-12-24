#!/usr/bin/env python3
"""Registre LIVE des modules — généré, jamais écrit à la main.

Principe (Ocyan 24/12) : la seule source de vérité est le système lui-même. Ce script n'écrit AUCUN fait ;
il interroge Prometheus en direct (empire:module:niveau, calculé par le rôle verite, que personne n'écrit)
et rend une projection en lecture seule. Aucun littéral de niveau, de nom ou d'état n'est codé ici : si une
ligne est fausse, c'est que le live est faux, pas la note. Rien à démystifier — c'est ça qui est ça.

Usage : registre_live.py [URL_PROMETHEUS]   (défaut http://100.64.0.2:9095)
Sort le Markdown sur stdout. Pour figer une vue datée : registre_live.py > etat/REGISTRE_LIVE.md
"""
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

PROM = sys.argv[1] if len(sys.argv) > 1 else "http://100.64.0.2:9095"

NIVEAUX = {
    "1": "DÉCIDÉ", "2": "INSTALLÉ", "3": "DÉMARRÉ", "4": "RÉPOND",
    "4.5": "PROBATION (EN SERVICE)", "5": "EN SERVICE",
}
ORDRE = ["5", "4.5", "4", "3", "2", "1"]


def q(expr, prom=PROM):
    """Interroge Prometheus et rend la liste `result` (effet de bord réseau, non testé)."""
    url = prom + "/api/v1/query?" + urllib.parse.urlencode({"query": expr})
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)["data"]["result"]


def _num_tri(num):
    return float(num) if num.replace(".", "").isdigit() else 1e9


def rendre(niveaux, illisibles_result, prom=PROM, stamp=""):
    """Fonction PURE : des résultats Prometheus bruts → le Markdown du registre.

    `niveaux` et `illisibles_result` sont des listes de séries Prometheus
    ([{"metric": {...}, "value": [ts, "v"]}, ...]). Aucun réseau ici : testable tel quel.
    """
    illisibles = {m["metric"].get("numero"): m["value"][1] for m in illisibles_result}
    lignes = []
    for m in niveaux:
        num = m["metric"].get("numero", "?")
        nom = m["metric"].get("module", "")
        niv = m["value"][1]
        lignes.append((_num_tri(num), num, nom, niv))
    lignes.sort(key=lambda t: (-float(t[3]) if t[3].replace(".", "").isdigit() else 0, t[0]))

    par_niveau = {}
    for _, _, _, niv in lignes:
        par_niveau[niv] = par_niveau.get(niv, 0) + 1

    out = []
    out.append("# Registre LIVE des modules — GÉNÉRÉ, NE PAS ÉDITER")
    out.append("")
    out.append(f"> Projection en lecture seule de `empire:module:niveau` sur Prometheus (`{prom}`), {stamp}.")
    out.append("> Personne n'écrit ces faits : ils sont recalculés du live par le rôle verite. Pour les changer,")
    out.append("> changez le système, pas ce fichier. Régénérer : `outils/registre_live.py > etat/REGISTRE_LIVE.md`.")
    out.append("")
    resume = " · ".join(f"{par_niveau[n]}×{n} ({NIVEAUX.get(n, '?')})" for n in ORDRE if n in par_niveau)
    out.append(f"**{len(lignes)} modules** : {resume}")
    out.append("")
    out.append("| # | module | niveau | état | illisible |")
    out.append("|---|--------|--------|------|-----------|")
    for _, num, nom, niv in lignes:
        etat = NIVEAUX.get(niv, niv)
        ill = illisibles.get(num, "0")
        ill = "" if ill in ("0", "") else f"preuve niv {ill} illisible"
        out.append(f"| {num} | {nom} | {niv} | {etat} | {ill} |")
    return "\n".join(out)


def main():
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    print(rendre(q("empire:module:niveau"), q("empire:module:illisible"), PROM, stamp))


if __name__ == "__main__":
    main()
