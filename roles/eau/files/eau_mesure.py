#!/usr/bin/env python3
"""Preuve de la règle « eau » (Ocyan 16/12 18:40, 17/12 13:22 « donc l'eau en priorité ») ; plafonds d'Ocyan du 18/12
14:23 ET : VPS sous 30 % de CPU (55 % depuis le 19/12 16:37Z, [F-18]), tour et portable jusqu'à 85 %.

Colle seulement : la mesure est celle de prometheus/node_exporter (déjà en service sur chaque machine), la preuve est
Gatus (TwiN/gatus), la répartition elle-même est faite par Prefect (pool « eau », une file par machine) et Nomad
(spread). Ce script lit node_exporter deux fois à quelques secondes d'écart, calcule le % de CPU occupé de chaque
machine (compteurs node_cpu_seconds_total), sa charge load1 / cœurs, sa RAM et son swap occupés (node_memory_*), puis :
  - écrit ~/empire-ia/etat/eau.txt (lisible) et eau.json, et ajoute une ligne à eau_historique.jsonl ;
  - pousse trois sondes Gatus : eau-vps-sous-25 (VPS sous son plafond, 30 % depuis le 18/12 ; le nom de la sonde
    reste pour ne pas casser les fiches qui la citent), eau-ecart (tour et portable sous leur plafond de 85 % ;
    même raison pour le nom ; une machine illisible = rouge, cause écrite) et eau-swap (aucune
    machine au swap saturé, 3e condition de la preuve de l'eau, coordination 18/12 07:19Z).

  eau_mesure.py --conf ~/.config/empire-ia/eau.json
  eau_mesure.py --tester      essai sans réseau ; imprime EAU_OK
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
POINTEUR = os.path.join(HOME, ".config/empire/gatus_pointer.sh")
GARDER = 720  # lignes d'historique gardées (24 h à un passage toutes les 2 min)

RE_CPU = re.compile(r'^node_cpu_seconds_total\{cpu="(\d+)",mode="([a-z_]+)"\} ([0-9.eE+-]+)$', re.M)
RE_LOAD = re.compile(r"^node_load1 ([0-9.eE+-]+)$", re.M)
# RAM et swap (coordinateur 17/12 20:12Z, point 3) : compteurs node_memory_* de node_exporter (collecteur meminfo).
RE_MEM = re.compile(r"^node_memory_(MemTotal|MemAvailable|SwapTotal|SwapFree)_bytes ([0-9.eE+-]+)$", re.M)
# Activité du swap (FOCUS [F-12] point 3, « aucun swap saturé ») : pages entrées et sorties du swap, compteurs
# node_vmstat_pswpin et node_vmstat_pswpout du collecteur vmstat de node_exporter (actif par défaut sous Linux).
RE_PSWP = re.compile(r"^node_vmstat_(pswpin|pswpout) ([0-9.eE+-]+)$", re.M)
# Portable Windows (Ocyan 18/12 14:25Z « Mon portable est prêt à avoir de la charge CPU ») : mesuré par
# prometheus-community/windows_exporter (collecteurs cpu, memory et pagefile, actifs par défaut). Windows n'a pas de
# load1 : la charge n'y est pas affichée. Le fichier d'échange (pagefile) tient le rôle du swap.
RE_WCPU = re.compile(r'^windows_cpu_time(?:_seconds)?_total\{core="([0-9,]+)",mode="([a-z_]+)"\} ([0-9.eE+-]+)$', re.M)
RE_WMEM = re.compile(r"^windows_memory_(physical_total|available)_bytes ([0-9.eE+-]+)$", re.M)
RE_WPAGE = re.compile(r"^windows_pagefile_(limit|free)_bytes\{[^}]*\} ([0-9.eE+-]+)$", re.M)
RE_WPSWP = re.compile(r"^windows_memory_swap_page_operations_total ([0-9.eE+-]+)$", re.M)
SWAP_SATURE_PCT = 90.0
GIO = 1024.0 ** 3


def lire(url, delai=5):
    with urllib.request.urlopen(url, timeout=delai) as r:
        return r.read().decode("utf-8", "replace")


def lire_post(url, corps, delai=10):
    req = urllib.request.Request(url, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=delai) as r:
        return r.read().decode("utf-8", "replace")


def part_prefect(api, lire_post=lire_post, maintenant=time.time, fenetre_s=3600):
    """Part du travail de chaque machine : exécutions Prefect finies sur la dernière heure, par file du pool eau
    (API officielle POST /flow_runs/filter). Rien n'est inventé : une API illisible donne {"erreur": ...}."""
    apres = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(maintenant() - fenetre_s))
    corps = {"flow_runs": {"end_time": {"after_": apres}}, "limit": 200}
    try:
        runs = json.loads(lire_post(api.rstrip("/") + "/flow_runs/filter", corps))
    except Exception as e:  # noqa: BLE001 : toute panne de lecture est dite telle quelle dans eau.txt
        return {"erreur": str(e)[:120]}
    part = {}
    for r in runs:
        c = part.setdefault(r.get("work_queue_name") or "?", {"ok": 0, "ko": 0})
        c["ok" if r.get("state_type") == "COMPLETED" else "ko"] += 1
    return part


def direct_prefect(api, lire_post=lire_post, maintenant=time.time, fenetre_s=900):
    """En direct (Ocyan 18/12 18:27Z « voir en live que la charge elle travaille sur mon PC portable puis sur la tour ») :
    exécutions Prefect finies sur les 15 dernières minutes, par machine (file du pool eau) et par déploiement, lues dans
    l'API officielle (POST /flow_runs/filter, puis POST /deployments/filter pour les noms). Une API illisible donne
    {"erreur": ...}."""
    apres = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(maintenant() - fenetre_s))
    try:
        runs = json.loads(lire_post(api.rstrip("/") + "/flow_runs/filter",
                                    {"flow_runs": {"end_time": {"after_": apres}}, "limit": 200}))
        ids = sorted({r.get("deployment_id") for r in runs if r.get("deployment_id")})
        noms = {}
        if ids:
            deps = json.loads(lire_post(api.rstrip("/") + "/deployments/filter",
                                        {"deployments": {"id": {"any_": ids}}, "limit": 200}))
            noms = {d.get("id"): d.get("name") for d in deps}
    except Exception as e:  # noqa: BLE001 : toute panne de lecture est dite telle quelle dans eau.txt
        return {"erreur": str(e)[:120]}
    direct = {}
    for r in runs:
        nom = noms.get(r.get("deployment_id")) or "sans déploiement"
        c = direct.setdefault(r.get("work_queue_name") or "?", {}).setdefault(nom, {"ok": 0, "ko": 0})
        c["ok" if r.get("state_type") == "COMPLETED" else "ko"] += 1
    return direct


def allocs_nomad(api, lire=lire):
    """[R-18] Preuve de Nomad par défaut : jobs que Nomad fait tourner en ce moment sur chaque machine, lus dans l'API
    officielle de Nomad (GET /v1/nodes, puis GET /v1/allocations, allocations « running » seulement). Une API illisible
    donne {"erreur": ...}."""
    base = api.rstrip("/")
    try:
        noeuds = json.loads(lire(base + "/v1/nodes"))
        allocs = json.loads(lire(base + "/v1/allocations"))
    except Exception as e:  # noqa: BLE001 : toute panne de lecture est dite telle quelle dans eau.txt
        return {"erreur": str(e)[:120]}
    res = {"noeuds": {n.get("Name") or "?": {"pool": n.get("NodePool") or "?", "statut": n.get("Status") or "?",
                                               "eligible": n.get("SchedulingEligibility") == "eligible"}
                      for n in noeuds},
           "allocs": {}}
    for a in allocs:
        if a.get("ClientStatus") != "running":
            continue
        jobs = res["allocs"].setdefault(a.get("NodeName") or "?", {})
        jobs[a.get("JobID") or "?"] = jobs.get(a.get("JobID") or "?", 0) + 1
    return res


def hotes_prefect(api, lire_post=lire_post, maintenant=time.time, fenetre_s=900, pool="eau"):
    """[R-18] Worker réel de chaque exécution Prefect des 15 dernières minutes. Prefect 3.9.8 ne pose que le pid dans
    infrastructure_pid : le worker est lu dans les logs de l'exécution (worker_id, POST /logs/filter) et nommé par
    POST /work_pools/<pool>/workers/filter. Dit où le travail a vraiment tourné, pas seulement la file qui l'a pris."""
    base = api.rstrip("/")
    apres = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(maintenant() - fenetre_s))
    try:
        runs = json.loads(lire_post(base + "/flow_runs/filter",
                                    {"flow_runs": {"end_time": {"after_": apres}}, "limit": 200}))
        ids = [r["id"] for r in runs if r.get("id")]
        logs = json.loads(lire_post(base + "/logs/filter", {"logs": {"flow_run_id": {"any_": ids}}, "limit": 200})) \
            if ids else []
        workers = json.loads(lire_post(base + "/work_pools/%s/workers/filter" % pool, {"limit": 200}))
    except Exception as e:  # noqa: BLE001 : toute panne de lecture est dite telle quelle dans eau.txt
        return {"erreur": str(e)[:120]}
    noms = {w.get("id"): w.get("name") for w in workers}
    worker_du_run = {}
    for lg in logs:
        if lg.get("worker_id") and lg.get("flow_run_id") not in worker_du_run:
            worker_du_run[lg["flow_run_id"]] = noms.get(lg["worker_id"], lg["worker_id"])
    hotes = {}
    for r in runs:
        files = hotes.setdefault(worker_du_run.get(r.get("id")) or "?", {})
        f = r.get("work_queue_name") or "?"
        files[f] = files.get(f, 0) + 1
    return hotes


def texte_nomad(nomad):
    if nomad is None:
        return []
    if "erreur" in nomad:
        return ["", "Nomad illisible (%s)" % nomad["erreur"]]
    lignes = ["", "Nomad (en direct, jobs en cours par machine) :"]
    for nom in sorted(set(nomad["noeuds"]) | set(nomad["allocs"])):
        n = nomad["noeuds"].get(nom, {"pool": "?", "statut": "inconnu de Nomad", "eligible": False})
        jobs = nomad["allocs"].get(nom, {})
        detail = ", ".join("%s %d" % (j, c) for j, c in sorted(jobs.items())) or "aucun job"
        lignes.append("  %s (pool %s, %s%s) : %s" % (nom, n["pool"], n["statut"],
                                                     "" if n["eligible"] else ", non éligible", detail))
    return lignes


def texte_hotes(hotes):
    if hotes is None:
        return []
    if "erreur" in hotes:
        return ["", "Machine réelle des exécutions : Prefect illisible (%s)" % hotes["erreur"]]
    lignes = ["", "Où le travail a vraiment tourné (Prefect, worker qui l'a pris, 15 dernières minutes) :"]
    if not hotes:
        lignes.append("  aucune exécution finie")
    for hote, files in sorted(hotes.items()):
        lignes.append("  %s : %s" % (hote, ", ".join("%s %d" % (f, c) for f, c in sorted(files.items()))))
    return lignes


def texte_direct(direct):
    if direct is None:
        return []
    if "erreur" in direct:
        return ["", "En direct : Prefect illisible (%s)" % direct["erreur"]]
    lignes = ["", "En direct (Prefect, 15 dernières minutes, par machine) :"]
    if not direct:
        lignes.append("  aucune exécution finie")
    for machine, deps in sorted(direct.items()):
        total = sum(c["ok"] + c["ko"] for c in deps.values())
        detail = ", ".join("%s %d%s" % (n, c["ok"] + c["ko"], " (%d en échec)" % c["ko"] if c["ko"] else "")
                           for n, c in sorted(deps.items(), key=lambda x: (-(x[1]["ok"] + x[1]["ko"]), x[0])))
        lignes.append("  %s %d : %s" % (machine, total, detail))
    return lignes


def texte_part(part):
    if part is None:
        return []
    if "erreur" in part:
        return ["", "Part du travail : Prefect illisible (%s)" % part["erreur"]]
    files = ", ".join("%s %d finies OK%s" % (f, c["ok"], ", %d en échec" % c["ko"] if c["ko"] else "")
                      for f, c in sorted(part.items())) or "aucune exécution finie"
    return ["", "Part du travail (Prefect, exécutions finies sur 1 h, par file) : " + files,
            "  (les échecs de la tour comptent temoin-echec, qui échoue exprès une fois par heure)"]


def compteurs(texte):
    """(occupé, total, cœurs, load1, steal) depuis un texte node_exporter. Inoccupé = idle + iowait. steal = temps
    que l'hyperviseur n'a pas donné à la machine : compté dans l'occupé (la machine ne l'a pas eu), montré à part."""
    tot = occ = vol = 0.0
    coeurs = set()
    windows = RE_WCPU.findall(texte)
    if windows and not RE_CPU.search(texte):
        for cpu, mode, val in windows:
            coeurs.add(cpu)
            tot += float(val)
            if mode != "idle":
                occ += float(val)
        return occ, tot, len(coeurs), None, 0.0
    for cpu, mode, val in RE_CPU.findall(texte):
        v = float(val)
        coeurs.add(cpu)
        tot += v
        if mode not in ("idle", "iowait"):
            occ += v
        if mode == "steal":
            vol += v
    m = RE_LOAD.search(texte)
    if not coeurs or not m:
        raise ValueError("node_cpu_seconds_total ou node_load1 absent")
    return occ, tot, len(coeurs), float(m.group(1)), vol


def memoire(texte):
    """{ram_pct, ram_gio, swap_pct, swap_gio} depuis node_exporter ; ram ou swap absent = clé absente."""
    v = {k: float(x) for k, x in RE_MEM.findall(texte)}
    w = {k: float(x) for k, x in RE_WMEM.findall(texte)}
    if "physical_total" in w and "available" in w and "MemTotal" not in v:
        v["MemTotal"], v["MemAvailable"] = w["physical_total"], w["available"]
        pages = RE_WPAGE.findall(texte)
        if pages:
            v["SwapTotal"] = sum(float(x) for k, x in pages if k == "limit")
            v["SwapFree"] = sum(float(x) for k, x in pages if k == "free")
    out = {}
    if v.get("MemTotal", 0) > 0 and "MemAvailable" in v:
        out["ram_pct"] = round(100.0 * (v["MemTotal"] - v["MemAvailable"]) / v["MemTotal"], 1)
        out["ram_gio"] = round(v["MemTotal"] / GIO, 1)
    if "SwapTotal" in v and "SwapFree" in v:
        out["swap_gio"] = round(v["SwapTotal"] / GIO, 1)
        out["swap_pct"] = round(100.0 * (v["SwapTotal"] - v["SwapFree"]) / v["SwapTotal"], 1) if v["SwapTotal"] > 0 else 0.0
    return out


def pages_swap(texte):
    """Pages entrées + sorties du swap depuis le démarrage ; None si le collecteur vmstat ne les donne pas."""
    v = dict(RE_PSWP.findall(texte))
    w = RE_WPSWP.search(texte)
    if w and not v:
        return float(w.group(1))
    return float(v["pswpin"]) + float(v["pswpout"]) if "pswpin" in v and "pswpout" in v else None


def pourcent(avant, apres):
    d_tot = apres[1] - avant[1]
    if d_tot <= 0:
        raise ValueError("compteurs CPU immobiles entre deux lectures")
    return round(100.0 * (apres[0] - avant[0]) / d_tot, 1)


FENETRE_MIN_S = 60
FENETRE_MAX_S = 600


def mesurer(machines, lire_fn=lire, pause=5.0, dormir=time.sleep, precedents=None, maintenant=time.time):
    """Rend {nom: {cpu_pct, charge_pct, coeurs, fenetre_s} ou {erreur}} pour chaque machine déclarée.
    CPU et steal : sur tout l'intervalle depuis le relevé précédent (precedents[nom], entre 60 et 600 s), comme le rate()
    de Prometheus ; sinon sur l'échantillon de quelques secondes. Coordination 18/12 16:03Z : une rafale de 30 s qui
    tombait dans l'échantillon de 5 s faisait passer le VPS de 20 % à 70 %."""
    precedents = precedents or {}
    avant, swap_avant, out = {}, {}, {}
    for nom, m in machines.items():
        try:
            texte_avant = lire_fn(m["url"])
            avant[nom] = compteurs(texte_avant)
            swap_avant[nom] = pages_swap(texte_avant)
        except Exception as e:
            out[nom] = {"erreur": "node_exporter %s : %s" % (m["url"], str(e)[:100])}
    if avant:
        dormir(pause)
    for nom in avant:
        try:
            texte = lire_fn(machines[nom]["url"])
            apres = compteurs(texte)
            t = maintenant()
            depart, fenetre = avant[nom], int(round(pause))
            p = precedents.get(nom) or {}
            if p and FENETRE_MIN_S <= t - p.get("t", 0) <= FENETRE_MAX_S and apres[1] > p.get("tot", 0) \
                    and apres[0] >= p.get("occ", 0):
                depart, fenetre = (p["occ"], p["tot"], None, None, p.get("vol", 0.0)), int(round(t - p["t"]))
            out[nom] = {"cpu_pct": pourcent(depart, apres), "coeurs": apres[2], "fenetre_s": fenetre,
                        "charge_pct": round(100.0 * apres[3] / apres[2], 1) if apres[3] is not None else None,
                        "steal_pct": round(100.0 * (apres[4] - depart[4]) / (apres[1] - depart[1]), 1),
                        "_compteurs": {"t": t, "occ": apres[0], "tot": apres[1], "vol": apres[4]}}
            out[nom].update(memoire(texte))
            pages = pages_swap(texte)
            if pages is not None and swap_avant.get(nom) is not None and pause > 0:
                out[nom]["swap_pages_s"] = round(max(0.0, pages - swap_avant[nom]) / pause, 1)
        except Exception as e:
            out[nom] = {"erreur": "node_exporter %s : %s" % (machines[nom]["url"], str(e)[:100])}
    return out


# 19/12 (Ocyan 03:06Z « plus de contradiction svp ») : une seule source par mesure. Le CPU, la RAM et le swap de chaque
# machine sont lus dans Prometheus de la tour (vérificateur indépendant), les mêmes séries que la charte
# (etat/garde_derive.txt) et Sloth (slo/eau.yaml) : machine:cpu_travail:pourcent est le chiffre jugé partout.
REQUETES_PROMETHEUS = {
    "travail": "machine:cpu_travail:pourcent",
    "steal": '100 * sum by (machine) (rate(node_cpu_seconds_total{mode="steal"}[5m]))'
             " / sum by (machine) (rate(node_cpu_seconds_total[5m]))",
    "coeurs": 'count by (machine) (node_cpu_seconds_total{mode="idle"})'
              ' or count by (machine) (windows_cpu_time_seconds_total{mode="idle"})',
    "load1": "sum by (machine) (node_load1)",
    "ram_total": "sum by (machine) (node_memory_MemTotal_bytes) or sum by (machine) (windows_memory_physical_total_bytes)",
    "ram_dispo": "sum by (machine) (node_memory_MemAvailable_bytes) or sum by (machine) (windows_memory_available_bytes)"
                 " or sum by (machine) (windows_memory_physical_free_bytes)",
    "swap_total": "sum by (machine) (node_memory_SwapTotal_bytes) or sum by (machine) (windows_pagefile_limit_bytes)",
    "swap_libre": "sum by (machine) (node_memory_SwapFree_bytes) or sum by (machine) (windows_pagefile_free_bytes)",
}


def requete_prometheus(api, expr, lire=None):
    """{machine: valeur} d'une requête instantanée de l'API officielle de Prometheus (/api/v1/query)."""
    lire = lire or (lambda u: urllib.request.urlopen(u, timeout=10).read().decode())
    d = json.loads(lire("%s/api/v1/query?%s" % (api.rstrip("/"), urllib.parse.urlencode({"query": expr}))))
    return {r["metric"].get("machine", "?"): float(r["value"][1]) for r in d.get("data", {}).get("result", [])}


def mesurer_prometheus(api, noms, lire=None):
    """Même forme que mesurer(), lue dans Prometheus. Une machine sans série machine:cpu_travail:pourcent est rendue
    illisible avec cette cause : eau.txt dit alors la même chose que la charte et Sloth."""
    try:
        v = {k: requete_prometheus(api, q, lire) for k, q in REQUETES_PROMETHEUS.items()}
    except Exception as e:
        return {n: {"erreur": "Prometheus %s : %s" % (api, str(e)[:100])} for n in noms}
    out = {}
    for n in noms:
        if n not in v["travail"]:
            out[n] = {"erreur": "aucune mesure dans Prometheus (machine:cpu_travail:pourcent absent)"}
            continue
        steal = round(v["steal"].get(n, 0.0), 1)
        coeurs = int(v["coeurs"].get(n, 0)) or 1
        m = {"cpu_pct": round(v["travail"][n] + steal, 1), "steal_pct": steal, "coeurs": coeurs,
             "charge_pct": round(100.0 * v["load1"][n] / coeurs, 1) if n in v["load1"] else None,
             "source": "Prometheus, moyenne 5 min"}
        if v["ram_total"].get(n) and n in v["ram_dispo"]:
            m["ram_pct"] = round(100.0 * (1 - v["ram_dispo"][n] / v["ram_total"][n]), 1)
            m["ram_gio"] = round(v["ram_total"][n] / GIO, 1)
        if n in v["swap_total"] and n in v["swap_libre"]:
            t = v["swap_total"][n]
            m["swap_gio"] = round(t / GIO, 1)
            m["swap_pct"] = round(100.0 * (1 - v["swap_libre"][n] / t), 1) if t else 0.0
        out[n] = m
    return out


def compteurs_a_garder(mesures):
    """Retire de chaque mesure les compteurs bruts et les rend, pour le relevé suivant (etat/eau_compteurs.json)."""
    return {nom: m.pop("_compteurs") for nom, m in mesures.items() if "_compteurs" in m}


def travail(m):
    """Travail de nos services : CPU occupé moins la part prise par l'hyperviseur (steal). Ocyan 18/12 14:10Z « Oui aux
    deux » : le VPS est jugé sur le travail de nos services, la part de l'hébergeur (crédits CPU de Hostinger, qu'aucun
    module ne contrôle) est affichée à côté. Même mesure pour l'écart : il compare la charge de nos services."""
    return round(max(0.0, m["cpu_pct"] - m.get("steal_pct", 0.0)), 1)


# Plafonds d'Ocyan (18/12 14:23 ET) : « la charge du CPU du VPS doit rester en bas de 30. La charge du CPU de la tour
# peut monter à 85. Puis la charge du CPU du PC portable peut également monter à 85. » Ils remplacent le VPS sous 25 %
# et l'écart de moins de 30 points entre machines. Le VPS doit rester SOUS son plafond, les autres peuvent l'atteindre.
# VPS relevé à 55 % le 19/12 16:37Z ([F-18]) : « okay donc on monte la limite permise a 55% pour le vps ».
PLAFONDS_PCT = {"vps": 55, "tour": 85, "portable": 85}


def plafonds(conf):
    p = dict(PLAFONDS_PCT)
    p.update({k: float(v) for k, v in (conf.get("plafonds_pct") or {}).items()})
    return p


def juger(mesures, conf):
    """Verdicts des deux sondes : (vps_ok, vps_raison, plafonds_ok, plafonds_raison, ecart). L'écart entre la machine
    la plus chargée et la moins chargée reste calculé, pour l'affichage seulement."""
    p = plafonds(conf)
    nom_vps = conf.get("machine_vps", "vps")
    plafond = float(p.get(nom_vps, PLAFONDS_PCT["vps"]))
    v = mesures.get(nom_vps, {})
    if "cpu_pct" in v:
        vps_ok = travail(v) < plafond
        vps_raison = "travail des services du VPS %.1f %% (plafond %.0f %%) ; à côté, part de l'hébergeur %.1f %%, " \
                     "total %.1f %%" % (travail(v), plafond, v.get("steal_pct", 0.0), v["cpu_pct"])
    else:
        vps_ok, vps_raison = False, "VPS illisible : %s" % v.get("erreur", "pas déclaré")
    illisibles = [n for n, m in mesures.items() if "cpu_pct" not in m]
    lues = {n: travail(m) for n, m in mesures.items() if "cpu_pct" in m}
    ecart = round(max(lues.values()) - min(lues.values()), 1) if len(lues) >= 2 else None
    autres = {n: c for n, c in lues.items() if n != nom_vps}
    depasses = ["%s %.1f %% (plafond %.0f %%)" % (n, c, p[n]) for n, c in sorted(autres.items())
                if n in p and c > float(p[n])]
    if illisibles:
        ok, raison = False, "machine(s) illisible(s) : %s" % ", ".join(sorted(illisibles))
    elif not autres:
        ok, raison = False, "aucune machine lue à côté du VPS"
    elif depasses:
        ok, raison = False, "au-dessus du plafond : %s" % ", ".join(depasses)
    else:
        ok = True
        raison = ", ".join("%s %.1f %% (plafond %s)" % (n, c, ("%.0f %%" % p[n]) if n in p else "aucun")
                           for n, c in sorted(autres.items()))
    return vps_ok, vps_raison, ok, raison, ecart


def juger_presence(mesures, conf):
    """(ok, raison) : chaque machine attendue dans l'eau (conf machines_attendues) est mesurée en ce moment. Une
    machine absente ou illisible = l'eau ne peut pas être prouvée (le portable compte, Ocyan 18/12 14:25Z)."""
    attendues = conf.get("machines_attendues") or sorted(mesures)
    manquent = [n for n in attendues if "cpu_pct" not in mesures.get(n, {})]
    if manquent:
        return False, "non mesurée(s) : %s" % ", ".join(manquent)
    return True, "%s mesurées" % ", ".join(attendues)


def juger_swap(mesures, conf):
    """(ok, raison) : un swap plein à SWAP_SATURE_PCT % ou plus est saturé (plus de place si la RAM manque)."""
    seuil = float(conf.get("swap_max_pct", SWAP_SATURE_PCT))
    pleins = ["%s %.1f %%" % (n, m["swap_pct"]) for n, m in sorted(mesures.items())
              if m.get("swap_gio", 0) > 0 and m.get("swap_pct", 0) >= seuil]
    illisibles = sorted(n for n, m in mesures.items() if "swap_pct" not in m)
    if pleins:
        return False, "saturé : %s (seuil %.0f %%)" % (", ".join(pleins), seuil)
    if illisibles:
        return False, "swap illisible : %s" % ", ".join(illisibles)
    return True, "aucun swap à %.0f %% ou plus" % seuil


def texte_memoire(m):
    ram = "RAM %5.1f %% de %.1f Gio" % (m["ram_pct"], m["ram_gio"]) if "ram_pct" in m else "RAM illisible"
    if "swap_pct" not in m:
        return ram + "   swap illisible"
    if m["swap_gio"] == 0:
        return ram + "   swap aucun"
    activite = "   activité %.1f pages/s" % m["swap_pages_s"] if "swap_pages_s" in m else ""
    return ram + "   swap %5.1f %% de %.1f Gio%s" % (m["swap_pct"], m["swap_gio"], activite)


def texte_lisible(horodatage, mesures, verdicts, historique, swap=None, part=None, direct=None, conf=None,
                  nomad=None, hotes=None):
    vps_ok, vps_raison, ecart_ok, ecart_raison, ecart = verdicts
    p = plafonds(conf or {})
    lignes = ["L'EAU : VPS sous %.0f %%, tour et portable jusqu'à %.0f %% de leur CPU (relevé %s, %s)" % (
        p["vps"], p["tour"], horodatage, "Prometheus de la tour, moyenne 5 min" if (conf or {}).get("prometheus_api")
        else "node_exporter"), ""]
    for nom in sorted(mesures):
        m = mesures[nom]
        if "cpu_pct" in m:
            charge = ("charge %5.1f %% (load1 / %d cœurs)" % (m["charge_pct"], m["coeurs"])
                      if m.get("charge_pct") is not None else "%d cœurs (Windows, pas de load1)" % m["coeurs"])
            lignes.append("  %-16s CPU %5.1f %%   %s   %s%s" % (nom, m["cpu_pct"], charge, texte_memoire(m), (
                "   (CPU mesuré sur %d s)" % m["fenetre_s"]) if m.get("fenetre_s") else ""))
            if m.get("steal_pct", 0) > 0:
                # 18/12 : 57 % du VPS pris par l'hyperviseur (crédits CPU de l'hébergeur). Compté dans le CPU (la machine ne
                # l'a pas eu), et dit à part : le travail des services est le reste.
                lignes.append("  %-16s     dont %.1f %% pris par l'hyperviseur (steal), travail des services %.1f %%" % (
                    "", m["steal_pct"], max(0.0, m["cpu_pct"] - m["steal_pct"])))
        else:
            lignes.append("  %-16s ILLISIBLE : %s" % (nom, m["erreur"]))
    lignes += ["", "  VPS sous %.0f %%   : %s (%s)" % (p["vps"], "OUI" if vps_ok else "NON", vps_raison),
               "  Plafonds        : %s (%s)" % ("OK" if ecart_ok else "DÉPASSÉ", ecart_raison)]
    if ecart is not None:
        lignes.append("  Écart (info)    : %.1f points entre la machine la plus chargée et la moins chargée" % ecart)
    if swap is not None:
        lignes.append("  Swap            : %s (%s)" % ("OK" if swap[0] else "SATURÉ", swap[1]))
    lignes += texte_nomad(nomad)
    lignes += texte_direct(direct)
    lignes += texte_hotes(hotes)
    lignes += texte_part(part)
    lignes += ["",
               "Derniers passages (heure, CPU % par machine) :"]
    for h in historique[-15:]:
        lignes.append("  %s  %s" % (h["quand"], "  ".join("%s %s" % (n, h["cpu"].get(n, "?")) for n in sorted(h["cpu"]))))
    return "\n".join(lignes) + "\n"


def pousser(sonde, ok):
    if os.path.exists(POINTEUR):
        subprocess.run(["sh", POINTEUR, sonde, "true" if ok else "false"], capture_output=True, timeout=20)


def passage(conf):
    chemin_c = os.path.join(ETAT, "eau_compteurs.json")
    try:
        with open(chemin_c, encoding="utf-8") as f:
            precedents = json.load(f)
    except (OSError, ValueError):
        precedents = {}
    if conf.get("prometheus_api"):
        mesures = mesurer_prometheus(conf["prometheus_api"], conf.get("machines_attendues") or [])
    else:
        mesures = mesurer(conf["machines"], precedents=precedents)
    os.makedirs(ETAT, exist_ok=True)
    with open(chemin_c + ".tmp", "w", encoding="utf-8") as f:
        json.dump(compteurs_a_garder(mesures), f)
    os.replace(chemin_c + ".tmp", chemin_c)
    verdicts = juger(mesures, conf)
    presence = juger_presence(mesures, conf)
    if not presence[0]:
        # Une machine attendue manque : ses plafonds ne peuvent pas être jugés (sonde eau-ecart rouge).
        verdicts = (verdicts[0], verdicts[1], False, "%s ; %s" % (presence[1], verdicts[3]), verdicts[4])
    swap = juger_swap(mesures, conf)
    quand = time.strftime("%Y-%m-%d %H:%M:%S")
    os.makedirs(ETAT, exist_ok=True)
    chemin_h = os.path.join(ETAT, "eau_historique.jsonl")
    historique = []
    if os.path.exists(chemin_h):
        with open(chemin_h, encoding="utf-8") as f:
            for ligne in f.readlines()[-(GARDER - 1):]:
                try:
                    historique.append(json.loads(ligne))
                except ValueError:
                    continue
    historique.append({"quand": quand, "cpu": {n: m.get("cpu_pct", "illisible") for n, m in mesures.items()},
                       "ram": {n: m.get("ram_pct", "illisible") for n, m in mesures.items()},
                       "swap": {n: m.get("swap_pct", "illisible") for n, m in mesures.items()},
                       "vps_ok": verdicts[0], "ecart": verdicts[4]})
    with open(chemin_h + ".tmp", "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(h, ensure_ascii=False) + "\n" for h in historique))
    os.replace(chemin_h + ".tmp", chemin_h)
    part = part_prefect(conf["prefect_api"]) if conf.get("prefect_api") else None
    direct = direct_prefect(conf["prefect_api"]) if conf.get("prefect_api") else None
    hotes = hotes_prefect(conf["prefect_api"]) if conf.get("prefect_api") else None
    nomad = allocs_nomad(conf["nomad_api"]) if conf.get("nomad_api") else None
    resultat = {"quand": quand, "machines": mesures, "vps_sous_plafond": verdicts[0], "vps_raison": verdicts[1],
                "ecart_ok": verdicts[2], "ecart_raison": verdicts[3], "ecart_points": verdicts[4],
                "plafonds_ok": verdicts[2], "plafonds_raison": verdicts[3], "plafonds_pct": plafonds(conf),
                "swap_ok": swap[0], "swap_raison": swap[1], "part_prefect": part,
                "direct_prefect_15min": direct, "hotes_prefect_15min": hotes, "nomad": nomad}
    for nom, contenu in (("eau.json", json.dumps(resultat, ensure_ascii=False, indent=1) + "\n"),
                         ("eau.txt", texte_lisible(quand, mesures, verdicts, historique, swap, part, direct, conf,
                                                       nomad, hotes))):
        with open(os.path.join(ETAT, nom + ".tmp"), "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(os.path.join(ETAT, nom + ".tmp"), os.path.join(ETAT, nom))
    pousser("eau-vps-sous-25", verdicts[0])
    pousser("eau-ecart", verdicts[2])
    pousser("eau-swap", swap[0])
    print("EAU vps=%s ecart=%s swap=%s | %s | %s | %s" % (verdicts[0], verdicts[2], swap[0], verdicts[1], verdicts[3],
                                                         swap[1]))
    return 0


def faux_texte(occ, idle, load, coeurs=2, vol=0, pswp=0):
    lignes = []
    for c in range(coeurs):
        lignes.append('node_cpu_seconds_total{cpu="%d",mode="steal"} %s' % (c, vol / coeurs))
        lignes.append('node_cpu_seconds_total{cpu="%d",mode="idle"} %s' % (c, idle / coeurs))
        lignes.append('node_cpu_seconds_total{cpu="%d",mode="iowait"} 0' % c)
        lignes.append('node_cpu_seconds_total{cpu="%d",mode="user"} %s' % (c, occ / coeurs))
    lignes.append("node_load1 %s" % load)
    lignes.append("node_memory_MemTotal_bytes %s" % (4 * GIO))
    lignes.append("node_memory_MemAvailable_bytes %s" % (3 * GIO))
    lignes.append("node_memory_SwapTotal_bytes %s" % (2 * GIO))
    lignes.append("node_memory_SwapFree_bytes %s" % (GIO / 2))
    lignes.append("node_vmstat_pswpin %s" % pswp)
    lignes.append("node_vmstat_pswpout %s" % pswp)
    return "\n".join(lignes) + "\n"


def tester():
    ko = []
    # VPS : 10 s occupées sur 100 = 10 % ; tour : 60 s sur 100 = 60 %.
    textes = {"http://v": [faux_texte(90, 900, 0.4, vol=10), faux_texte(96, 990, 0.4, vol=14, pswp=25)],
              "http://t": [faux_texte(100, 900, 2.0, 4), faux_texte(160, 940, 2.0, 4)]}

    def lire_faux(url):
        if url == "http://absent":
            raise OSError("refusé")
        return textes[url].pop(0)

    m = mesurer({"vps": {"url": "http://v"}, "tour": {"url": "http://t"}}, lire_fn=lire_faux, dormir=lambda s: None)
    if m.get("vps", {}).get("cpu_pct") != 10.0 or m.get("tour", {}).get("cpu_pct") != 60.0:
        ko.append("pourcentages %r" % m)
    if m["vps"].get("steal_pct") != 4.0 or m["tour"].get("steal_pct") != 0.0:
        ko.append("steal %r" % m)
    if m["vps"].get("charge_pct") != 20.0 or m["tour"].get("coeurs") != 4:
        ko.append("charge %r" % m)
    if m["vps"].get("ram_pct") != 25.0 or m["vps"].get("swap_pct") != 75.0 or m["vps"].get("swap_gio") != 2.0:
        ko.append("mémoire %r" % m)
    if memoire("node_memory_MemTotal_bytes 1\n") != {} or "swap aucun" not in texte_memoire(
            {"ram_pct": 1.0, "ram_gio": 1.0, "swap_pct": 0.0, "swap_gio": 0.0}):
        ko.append("mémoire absente")
    v = juger(m, {"plafonds_pct": {"tour": 50}})
    if not v[0] or v[2] or v[4] != 54.0:
        ko.append("verdict plafond tour %r" % (v,))
    v = juger({"vps": {"cpu_pct": 55.0}, "tour": {"cpu_pct": 85.0}}, {})
    if v[0] or not v[2]:
        ko.append("verdict plafond %r" % (v,))
    v = juger({"vps": {"cpu_pct": 46.0, "steal_pct": 23.5}, "tour": {"cpu_pct": 29.0}}, {})
    if not v[0] or "travail des services du VPS 22.5 %" not in v[1] or "part de l'hébergeur 23.5 %" not in v[1]:
        ko.append("verdict sans la part de l'hébergeur %r" % (v,))
    rep = {"machine:cpu_travail:pourcent": [("vps", 14.0), ("tour", 30.0)], "node_cpu_seconds_total{mode=\"steal\"}": [("vps", 1.0)],
           "count by (machine) (node_cpu_seconds_total": [("vps", 2), ("tour", 4)], "node_load1": [("vps", 0.4)],
           "node_memory_MemTotal_bytes": [("vps", 4 * GIO)], "node_memory_MemAvailable_bytes": [("vps", 3 * GIO)],
           "node_memory_SwapTotal_bytes": [("vps", 2 * GIO)], "node_memory_SwapFree_bytes": [("vps", GIO / 2)]}

    def lire_prom(url):
        q = urllib.parse.parse_qs(url.split("?", 1)[1])["query"][0]
        cle = next((k for k in rep if q.startswith(k) or k in q.split(" or ")[0]), None)
        res = [{"metric": {"machine": n}, "value": [0, str(x)]} for n, x in rep.get(cle, [])]
        return json.dumps({"status": "success", "data": {"result": res}})

    mp = mesurer_prometheus("http://prom", ["vps", "tour", "portable"], lire_prom)
    if mp["vps"].get("cpu_pct") != 15.0 or travail(mp["vps"]) != 14.0 or mp["tour"].get("coeurs") != 4:
        ko.append("prometheus cpu %r" % mp)
    if mp["vps"].get("ram_pct") != 25.0 or mp["vps"].get("swap_pct") != 75.0 or mp["vps"].get("charge_pct") != 20.0:
        ko.append("prometheus mémoire %r" % mp)
    if "aucune mesure dans Prometheus" not in mp["portable"].get("erreur", ""):
        ko.append("prometheus machine absente %r" % mp)
    m2 = mesurer({"vps": {"url": "http://absent"}}, lire_fn=lire_faux, dormir=lambda s: None)
    v = juger(dict(m2, tour={"cpu_pct": 5.0}), {})
    if v[0] or v[2] or "illisible" not in v[3]:
        ko.append("machine illisible %r" % (v,))
    t = texte_lisible("maintenant", m, juger(m, {}), [{"quand": "x", "cpu": {"vps": 10.0}}])
    if "dont 4.0 % pris par l'hyperviseur (steal), travail des services 6.0 %" not in t:
        ko.append("texte steal")
    if "VPS sous 55 %   : OUI" not in t or "Plafonds        : OK" not in t or "swap  75.0 % de 2.0 Gio" not in t:
        ko.append("texte")
    if m["vps"].get("swap_pages_s") != 10.0 or m["tour"].get("swap_pages_s") != 0.0:
        ko.append("activité swap %r" % m)
    s1 = juger_swap(m, {})
    if not s1[0] or juger_swap(m, {"swap_max_pct": 75})[0]:
        ko.append("verdict swap plein %r" % (s1,))
    if juger_swap({"vps": {"swap_pct": 50.0, "swap_gio": 2.0}, "tour": {"swap_pct": 0.0, "swap_gio": 0.0}}, {}) != (
            True, "aucun swap à 90 % ou plus"):
        ko.append("verdict swap OK")
    t2 = texte_lisible("x", {"tour": {"cpu_pct": 1.0, "charge_pct": 1.0, "coeurs": 4, "ram_pct": 1.0, "ram_gio": 1.0,
                                      "swap_pct": 99.2, "swap_gio": 4.0, "swap_pages_s": 0.0}},
                       juger({}, {}), [], juger_swap({"tour": {"swap_pct": 99.2, "swap_gio": 4.0}}, {}))
    if "Swap            : SATURÉ (saturé : tour 99.2 % (seuil 90 %))" not in t2 or "activité 0.0 pages/s" not in t2:
        ko.append("texte swap")
    print("EAU_OK" if not ko else "EAU_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    ap = argparse.ArgumentParser()
    ap.add_argument("--conf", default=os.path.join(HOME, ".config/empire-ia/eau.json"))
    a = ap.parse_args()
    with open(os.path.expanduser(a.conf), encoding="utf-8") as f:
        sys.exit(passage(json.load(f)))
