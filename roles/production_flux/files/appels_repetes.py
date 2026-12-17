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
    """-> candidats de la porte : même empreinte vue 2 fois ou plus sur 7 jours, avec l'appelant.
    Seuls les appels d'inférence comptent (champ « inference » de la porte) : un GET de quota ou de liste de modèles
    n'est pas un appel de modèle. Chaque groupe dit combien d'appels ont reçu une réponse (statut ok) et combien ont
    été refusés avant le modèle (garde, verrou, 429), son chemin, son modèle, son rôle, et sa première et dernière heure."""
    compte, qui, statuts, quoi, bornes = Counter(), defaultdict(Counter), defaultdict(Counter), {}, {}
    # Signature de chaque groupe, pour trouver son émetteur sans lire le corps (la porte ne le garde pas) : jetons
    # d'entrée et de sortie médians, voie (proxy, bibliothèque, cli) et écart médian entre deux appels.
    jet_e, jet_s, voies, instants = defaultdict(list), defaultdict(list), defaultdict(Counter), defaultdict(list)
    for d in lignes:
        e = d.get("empreinte")
        if d.get("inference") is False:
            continue
        brut = d.get("ts") or d.get("t") or d.get("date")
        ts = brut
        if isinstance(ts, str):
            try:
                ts = time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
            except ValueError:
                ts = None
        if not e or (isinstance(ts, (int, float)) and maintenant - ts > JOURS * 86400):
            continue
        compte[e] += 1
        qui[e][d.get("appelant") or d.get("caller") or "inconnu"] += 1
        statuts[e][d.get("statut") or "?"] += 1
        tk = d.get("tokens") if isinstance(d.get("tokens"), dict) else {}
        if isinstance(tk.get("entree"), (int, float)):
            jet_e[e].append(tk["entree"])
        if isinstance(tk.get("sortie"), (int, float)):
            jet_s[e].append(tk["sortie"])
        voies[e][d.get("voie") or "?"] += 1
        if isinstance(ts, (int, float)):
            instants[e].append(ts)
        quoi.setdefault(e, {"chemin": d.get("chemin"), "modele": d.get("modele"), "role": d.get("role"),
                            "outils": d.get("outils")})
        if isinstance(brut, str):
            b = bornes.setdefault(e, [brut[:16], brut[:16]])
            b[0], b[1] = min(b[0], brut[:16]), max(b[1], brut[:16])
    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else None

    def ecart(v):
        v = sorted(v)
        return round(med([b - a for a, b in zip(v, v[1:])]) / 60, 1) if len(v) > 1 else None
    return [dict({"source": "porte", "empreinte": e, "n": n, "appelants": dict(qui[e]), "statuts": dict(statuts[e]),
                  "servis": statuts[e].get("ok", 0), "de": (bornes.get(e) or [None, None])[0],
                  "a": (bornes.get(e) or [None, None])[1], "jetons_entree_med": med(jet_e[e]),
                  "jetons_sortie_med": med(jet_s[e]), "voies": dict(voies[e]), "ecart_med_min": ecart(instants[e])},
                 **quoi.get(e, {}))
            for e, n in compte.most_common() if n >= 2]


def ligne_groupe(c):
    """Une ligne lisible pour un groupe de la porte (rapport et squelette.txt)."""
    return ("porte %5d fois (%d servis par le modèle)  appelant %s, rôle %s, %s %s, de %s à %s,"
            " jetons médians %s entrée / %s sortie, un appel toutes les %s min"
            % (c["n"], c.get("servis", 0), ", ".join("%s %d" % kv for kv in sorted(c["appelants"].items(), key=lambda kv: -kv[1])),
               c.get("role") or "?", c.get("modele") or "?", "avec outils" if c.get("outils") else "sans outils",
               c.get("de") or "?", c.get("a") or "?", c.get("jetons_entree_med", "?"), c.get("jetons_sortie_med", "?"),
               c.get("ecart_med_min", "?")))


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
        t.append("  " + ligne_groupe(c))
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
    lignes = [{"empreinte": "a", "appelant": "texte", "ts": now - 10, "statut": "ok"},
              {"empreinte": "a", "appelant": "texte", "ts": now - 20, "statut": "verrou"},
              {"empreinte": "b", "appelant": "juge", "ts": now - 30},
              {"empreinte": "g", "inference": False, "ts": now - 5}, {"empreinte": "g", "inference": False, "ts": now - 6},
              {"empreinte": "c", "ts": now - 9 * 86400}, {"empreinte": "c", "ts": now - 9 * 86400}]
    p = porte(lignes, now)
    if [x["empreinte"] for x in p] != ["a"] or p[0]["n"] != 2 or p[0]["appelants"] != {"texte": 2} \
            or p[0]["servis"] != 1 or "servis par le modèle" not in ligne_groupe(p[0]):
        ko.append("porte:%s" % p)
    if "HAVING n >= 2" not in REQUETE or "GENERATION" not in REQUETE:
        ko.append("requete")
    print("REPETES_OK" if not ko else "REPETES_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(rapport())
