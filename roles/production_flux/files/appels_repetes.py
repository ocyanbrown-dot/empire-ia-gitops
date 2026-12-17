#!/usr/bin/env python3
"""Appels de modèle répétés : candidats à devenir du code (règle d'Ocyan 15/12 : « dès que un même appel arrive deux
fois, il est automatiquement transformé en squelette »).

Sources (modules officiels, rien d'inventé) :
  1. Langfuse (langfuse/langfuse), sur la tour : chaque génération tracée (table ClickHouse observations, type GENERATION),
     regroupée par nom + empreinte MD5 de l'entrée, sur 7 jours.
  2. La porte LLM (porte/logs/porte.jsonl) : champ « empreinte » de chaque appel, sur 7 jours.
Un appel vu 2 fois ou plus = candidat. Le rapport dit quoi, combien, qui l'appelle ; la conversion en code se fait par
le cache Prefect INPUTS (mêmes entrées = même résultat, sans modèle) puis par DSPy + GEPA une fois le juge vert.

  appels_repetes.py            rapport -> ~/empire-ia/etat/appels_repetes.json et .txt ; sonde Gatus reel-appels-repetes
  appels_repetes.py --tester   essais sans réseau ; imprime REPETES_OK
"""
import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict

HOME = os.path.expanduser("~")
E = os.path.join(HOME, "empire-ia")
SORTIE = os.path.join(E, "etat/appels_repetes")
PORTE = os.path.join(E, "porte/logs/porte.jsonl")
POINTEUR = os.path.join(HOME, ".config/empire/gatus_pointer.sh")
JOURS = 7
REQUETE = """SELECT name, coalesce(provided_model_name, '') AS modele, lower(hex(MD5(coalesce(input, '')))) AS h,
 count() AS n, any(substring(coalesce(input, ''), 1, 160)) AS extrait
FROM observations WHERE type = 'GENERATION' AND start_time > now() - INTERVAL %d DAY
GROUP BY name, modele, h HAVING n >= 2 ORDER BY n DESC LIMIT 40 FORMAT JSONEachRow""" % JOURS


def langfuse():
    """-> (liste de candidats, cause d'échec ou None). Lecture seule, par la commande officielle clickhouse-client."""
    cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "tour", "docker", "exec", "-i",
           "langfuse-clickhouse-1", "sh", "-c",
           'clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD"']
    try:
        r = subprocess.run(cmd, input=REQUETE, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return [], "Langfuse injoignable : %s" % type(e).__name__
    if r.returncode != 0:
        return [], "Langfuse (ClickHouse) code %d : %s" % (r.returncode, (r.stderr or r.stdout).strip()[-200:])
    out = []
    for ligne in r.stdout.splitlines():
        try:
            d = json.loads(ligne)
        except ValueError:
            continue
        out.append({"source": "langfuse", "nom": d.get("name") or "(sans nom)", "modele": d.get("modele"),
                    "empreinte": d.get("h"), "n": int(d.get("n", 0)), "extrait": d.get("extrait", "")})
    return out, None


def porte(lignes, maintenant):
    """-> candidats de la porte : même empreinte vue 2 fois ou plus sur 7 jours, avec l'appelant."""
    compte, qui = Counter(), defaultdict(Counter)
    for d in lignes:
        e = d.get("empreinte")
        ts = d.get("ts") or d.get("t") or d.get("date")
        if isinstance(ts, str):
            try:
                ts = time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
            except ValueError:
                ts = None
        if not e or (isinstance(ts, (int, float)) and maintenant - ts > JOURS * 86400):
            continue
        compte[e] += 1
        qui[e][d.get("appelant") or d.get("caller") or "inconnu"] += 1
    return [{"source": "porte", "empreinte": e, "n": n, "appelants": dict(qui[e])}
            for e, n in compte.most_common() if n >= 2]


def lire_porte():
    out = []
    try:
        with open(PORTE, encoding="utf-8") as f:
            for l in f:
                try:
                    out.append(json.loads(l))
                except ValueError:
                    pass
    except OSError as e:
        return out, "porte.jsonl illisible (%s)" % type(e).__name__
    return out, None


def rapport():
    lf, cause_lf = langfuse()
    lignes, cause_p = lire_porte()
    po = porte(lignes, time.time())
    res = {"jours": JOURS, "date": time.strftime("%Y-%m-%dT%H:%M:%S"), "langfuse": lf, "porte": po,
           "causes": [c for c in (cause_lf, cause_p) if c]}
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    json.dump(res, open(SORTIE + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    t = ["Appels de modèle répétés sur %d jours (candidats à devenir du code) :" % JOURS]
    for c in lf[:15]:
        t.append("  Langfuse  %3d fois  %s (%s) : %s" % (c["n"], c["nom"], c["modele"] or "?", c["extrait"][:90].replace("\n", " ")))
    for c in po[:15]:
        t.append("  porte     %3d fois  empreinte %s, appelé par %s" % (c["n"], c["empreinte"][:12], c["appelants"]))
    if not lf and not po:
        t.append("  aucun appel répété trouvé")
    for c in res["causes"]:
        t.append("  NON LU : " + c)
    open(SORTIE + ".txt", "w", encoding="utf-8").write("\n".join(t) + "\n")
    print("\n".join(t))
    ok = not res["causes"]
    if os.path.exists(POINTEUR):
        subprocess.run([POINTEUR, "reel-appels-repetes", "true" if ok else "false"], capture_output=True, timeout=20)
    return 0 if ok else 1


def tester():
    ko = []
    now = time.time()
    lignes = [{"empreinte": "a", "appelant": "texte", "ts": now - 10}, {"empreinte": "a", "appelant": "texte", "ts": now - 20},
              {"empreinte": "b", "appelant": "juge", "ts": now - 30},
              {"empreinte": "c", "ts": now - 9 * 86400}, {"empreinte": "c", "ts": now - 9 * 86400}]
    p = porte(lignes, now)
    if [x["empreinte"] for x in p] != ["a"] or p[0]["n"] != 2 or p[0]["appelants"] != {"texte": 2}:
        ko.append("porte:%s" % p)
    if "HAVING n >= 2" not in REQUETE or "GENERATION" not in REQUETE:
        ko.append("requete")
    print("REPETES_OK" if not ko else "REPETES_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(rapport())
