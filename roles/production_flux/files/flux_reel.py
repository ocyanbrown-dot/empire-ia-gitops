#!/usr/bin/env python3
"""flux_reel.py : le flux Prefect « reel », le seul appelant de la chaîne de production (lot 10d, 17/12).

Pourquoi (Ocyan 17/12 01:53 UTC) : les 126 modules de production sont installés quelque part, mais rien ne les appelait ;
prod_reels.sh (gardé sur le disque, plus appelé par ce flux) recyclait de vieux clips. Ce flux appelle chaque étape dans
l'ordre de la chaîne, place chaque étape sur la ressource la moins chargée (règle « eau » d'Ocyan : chaque appareil au même %
de sa capacité), dit pour chaque étape EN SERVICE ou PAS EN SERVICE avec la cause, et pointe une sonde Gatus par étape.

Squelette et muscles (Ocyan 17/12 01:53) : le code fait tout ; un modèle n'est appelé que dans 3 tâches (adapter le texte de la
virale, juger, écrire la réponse DM). Ces 3 tâches ont le cache Prefect INPUTS : la même entrée n'est jamais payée deux fois.

Le plan qui dit quelle étape s'allume à quel lot : ~/empire-ia/etat/plan_production.md (copie de docs/PLAN_PRODUCTION.md du dépôt).
Code de colle seulement : chaque étape appelle des modules officiels (nom et dépôt dans ETAPES).

  flux_reel.py --tester      essais sans réseau ni modèle (placement, budget, cache) ; imprime FLUX_OK, code 0
Qui lance : Hermes, tâche cron « chaine-reel-lancer » (script sans modèle) chaque jour à 05:30 heure de Sherbrooke.
Déploiements (deployer_flux.py) : etape/vps, etape/tour (travaux placés sur les workers).
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from prefect import flow, task
from prefect.cache_policies import INPUTS
from prefect.states import Completed, Failed

HOME = os.path.expanduser("~")
E = os.path.join(HOME, "empire-ia")
RESSOURCES = os.environ.get("FLUX_RESSOURCES", os.path.join(HOME, ".config/empire-ia/ressources.json"))
ETAT = os.environ.get("FLUX_ETAT", os.path.join(E, "etat/flux_reel"))
EAU_JSON = os.environ.get("FLUX_EAU_JSON", os.path.join(E, "etat/eau.json"))
POINTEUR = os.path.join(HOME, ".config/empire/gatus_pointer.sh")
ET = ZoneInfo("America/Toronto")
COMPTES = ["alwaysgraceblair", "nicoleandjacques"]

# La chaîne d'un Reel, dans l'ordre où le Reel se fabrique. « lot » = le lot GitOps qui branche l'appel réel de l'étape
# (ordre de mise en service : ce qui a vendu en octobre d'abord, docs/PLAN_PRODUCTION.md). « type » décide où l'étape peut
# tourner : cpu (toute machine avec un worker), gpu (tour si sa mémoire suffit, sinon RunPod), llm (Claude Code, sur le VPS),
# saas (service en ligne d'Ocyan, appelé depuis le VPS). « appel » = None tant que le lot n'a pas branché l'étape.
ETAPES = [
    {"n": 1, "nom": "chasse", "titre": "copier une vraie virale du jour (2 portée pour 1 vente)", "type": "cpu", "lot": "12",
     "modules": ["yt-dlp (yt-dlp/yt-dlp)", "Instaloader (instaloader/instaloader)", "API IG par Chrome CDP", "chasse.py (uiautomator2)"],
     "appel": None},
    {"n": 2, "nom": "dissection", "titre": "plans, texte mot pour mot, police, son, temps forts, pourquoi ça marche", "type": "cpu", "lot": "18",
     "modules": ["ffmpeg (FFmpeg/FFmpeg)", "faster-whisper (SYSTRAN/faster-whisper)", "PaddleOCR (PaddlePaddle/PaddleOCR)",
                 "librosa (librosa/librosa)", "Kallaway (grilles)"],
     "appel": None},
    {"n": 3, "nom": "texte", "titre": "texte de la virale adapté par Claude (muscle 1 sur 3)", "type": "llm", "lot": "13",
     "modules": ["Claude Code (claude -p)", "cache Prefect INPUTS"], "appel": None},
    {"n": 4, "nom": "effacement", "titre": "effacer le texte incrusté de la virale", "type": "gpu", "lot": "19",
     "modules": ["LaMa (advimman/lama)", "ProPainter (sczhou/ProPainter)"], "appel": None},
    {"n": 5, "nom": "detourage", "titre": "détourer les personnes (fond gris 128 à Ocyan)", "type": "gpu", "lot": "19",
     "modules": ["SAM 2 (facebookresearch/sam2)", "MatAnyone 2 (pq-yang/MatAnyone2)"], "appel": None},
    {"n": 6, "nom": "generation", "titre": "Genjutsu motion control 480p 9:16, sous garde de coût, OK d'Ocyan par lot", "type": "saas", "lot": "11",
     "modules": ["Higgsfield Genjutsu (MCP et SDK Higgsfield)", "garde de coût 5 $ par opération, 20 $ par jour"], "appel": None},
    {"n": 7, "nom": "incrustation", "titre": "miroir, texte posé comme dans Edits (serif blanc, âge rose Oswald), son de la virale", "type": "cpu",
     "lot": "13", "modules": ["Remotion (remotion-dev/remotion)", "polices d'Edits", "ffmpeg hflip"], "appel": None},
    {"n": 8, "nom": "finition", "titre": "revue d'images, look, -14 LUFS, 1080x1920", "type": "cpu", "lot": "20",
     "modules": ["ffmpeg loudnorm", "color-matcher (hahnec/color-matcher)", "VMAF (Netflix/vmaf)"], "appel": None},
    {"n": 9, "nom": "juge", "titre": "juge calibré sur les verdicts d'Ocyan (muscle 2 sur 3)", "type": "llm", "lot": "21",
     "modules": ["juge_reel.py + juge_fiabilite.py", "Langfuse (langfuse/langfuse)", "DSPy + GEPA (après le juge vert)"], "appel": None},
    {"n": 10, "nom": "livraison", "titre": "ready/ + mot-clé Eversell + lien LinkTwin + produit, publication après le oui d'Ocyan", "type": "saas",
     "lot": "14", "modules": ["Eversell (seul répondeur DM)", "LinkTwin MCP", "publier_reels_jour.py (API Graph)"], "appel": None},
]


def maintenant():
    return datetime.now(ET)


def lire_json(chemin, defaut=None):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire_json(chemin, donnees):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin + ".tmp", "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    os.replace(chemin + ".tmp", chemin)


def pointer(sonde, ok):
    """Pousse le résultat d'une sonde Gatus (external-endpoint). Sur la tour, pas de pointeur : le parent pointe."""
    if os.path.exists(POINTEUR):
        subprocess.run([POINTEUR, sonde, "true" if ok else "false"], capture_output=True, timeout=20)


# ---------------------------------------------------------------- charge de chaque ressource (règle « eau »)
def charge_node_exporter(url, delai=5):
    """% d'occupation CPU d'une machine = load1 / nombre de cœurs, lu sur son node_exporter (prometheus/node_exporter)."""
    with urllib.request.urlopen(url, timeout=delai) as r:
        texte = r.read().decode("utf-8", "replace")
    m = re.search(r"^node_load1 ([0-9.eE+-]+)$", texte, re.M)
    coeurs = {c for c in re.findall(r'^node_cpu_seconds_total\{cpu="(\d+)",mode="idle"\}', texte, re.M)}
    if not m or not coeurs:
        raise ValueError("node_load1 ou node_cpu_seconds_total absent")
    return round(100.0 * float(m.group(1)) / len(coeurs), 1), len(coeurs)


def charge_eau(chemin, nom, age_max=600):
    """Charge d'une machine lue dans etat/eau.json (eau_mesure.py, toutes les 2 min) : rend (pct, coeurs).
    Couvre le portable Windows (windows_exporter, sans node_exporter). Le pct est le travail des services : CPU occupé
    moins la part de l'hébergeur (steal), même mesure que la sonde eau-vps-sous-25. Lève ValueError si trop vieux."""
    age = time.time() - os.path.getmtime(chemin)
    if age > age_max:
        raise ValueError("eau.json trop vieux (%d s)" % age)
    with open(chemin, encoding="utf-8") as f:
        m = json.load(f).get("machines", {}).get(nom) or {}
    if "cpu_pct" not in m:
        raise ValueError("%s absent ou illisible dans eau.json (%s)" % (nom, m.get("erreur", "pas de mesure")))
    return round(max(0.0, m["cpu_pct"] - m.get("steal_pct", 0.0)), 1), m.get("coeurs")


def choisir(type_etape, ressources):
    """Choisit la ressource d'une étape. ressources = {nom: {pool, en_ligne, charge_pct, types, cause}}.
    Rend (nom, raison) ou (None, cause). Règle « eau » : parmi celles qui savent faire ce type, la moins chargée en %."""
    candidates = []
    refus = []
    for nom, r in sorted(ressources.items()):
        if type_etape not in r.get("types", []):
            continue
        if not r.get("en_ligne"):
            refus.append("%s : %s" % (nom, r.get("cause") or "pas de worker Prefect en ligne"))
            continue
        if type_etape == "gpu" and r.get("gpu_a_mesurer") and not r.get("gpu_ok"):
            refus.append("%s : %s" % (nom, r.get("cause_gpu") or "mémoire GPU pas encore mesurée sur un vrai travail"))
            continue
        if r.get("depense") and not r.get("ok_ocyan"):
            refus.append("%s : dépense, attend l'OK d'Ocyan pour ce lot" % nom)
            continue
        pct = r.get("charge_pct") if r.get("charge_pct") is not None else 1000.0
        # Une ressource payante (RunPod) passe après toutes les gratuites, même moins chargée. Une machine au-dessus
        # de son plafond (VPS 25 %, règle « eau » d'Ocyan) passe après toutes celles qui sont sous le leur.
        dessus = 1 if r.get("plafond_pct") is not None and pct >= float(r["plafond_pct"]) else 0
        candidates.append((1 if r.get("depense") else 0, dessus, pct, nom))
    if not candidates:
        return None, "aucune ressource pour « %s » : %s" % (type_etape, " ; ".join(refus) or "aucune déclarée")
    candidates.sort()
    _, dessus, pct, nom = candidates[0]
    autres = ", ".join(("%s %.0f %%" % (n, p)) if p < 1000 else n for _, _, p, n in candidates[1:])
    lu = ("à %.0f %% de sa capacité" % pct) if pct < 1000 else "(charge non mesurée)"
    if dessus:
        lu += ", au-dessus de son plafond de %.0f %% (aucune autre machine en ligne)" % float(ressources[nom]["plafond_pct"])
    return nom, "%s %s%s" % (nom, lu, (" (autres : %s)" % autres) if autres else "")


# ---------------------------------------------------------------- les 3 muscles (seuls appels de modèle de la chaîne)
def claude(modele, consigne, delai=600):
    """Claude Code en mode non interactif (le « cloud Claude » d'Ocyan). Rend le texte ; lève RuntimeError sinon."""
    binaire = os.path.join(HOME, ".local/bin/claude")
    r = subprocess.run([binaire, "-p", "--model", modele, consigne], capture_output=True, text=True, timeout=delai)
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError("claude -p %s : code %d : %s" % (modele, r.returncode, (r.stderr or r.stdout).strip()[-200:]))
    return r.stdout.strip()


@task(name="muscle-texte", cache_policy=INPUTS, persist_result=True, retries=1)
def adapter_texte(fiche_dissection: str, regles_compte: str) -> str:
    """Muscle 1 : adapter le texte de la virale (jamais l'inventer). Même fiche + mêmes règles = résultat en cache."""
    return claude("sonnet", "Adapte ce texte de Reel viral au compte, sans inventer, en gardant la structure qui marche.\n\n"
                  "RÈGLES DU COMPTE :\n%s\n\nFICHE DE LA VIRALE :\n%s" % (regles_compte, fiche_dissection))


@task(name="muscle-juge", cache_policy=INPUTS, persist_result=True, retries=1)
def juger(planche: str, consigne_juge: str) -> str:
    """Muscle 2 : le juge (consigne BRIEF_JUGE, calibrée sur les verdicts d'Ocyan)."""
    return claude("sonnet", "%s\n\nREEL À JUGER :\n%s" % (consigne_juge, planche))


@task(name="muscle-dm", cache_policy=INPUTS, persist_result=True, retries=1)
def ecrire_dm(promesse: str, mot: str, regles_dm: str) -> str:
    """Muscle 3 : le message que Eversell envoie pour un mot (Eversell reste le seul envoyeur)."""
    return claude("haiku", "%s\n\nMOT : %s\nPROMESSE DU REEL : %s" % (regles_dm, mot, promesse))


# ---------------------------------------------------------------- étape exécutée par un worker (vps, tour, portables, runpod)
@flow(name="etape", log_prints=True)
def etape(nom: str, parametres: dict | None = None):
    """Travail placé sur une machine par le flux « reel ». Rend son résultat dans le message de l'état (lu par le parent)."""
    parametres = parametres or {}
    machine = platform.node()  # os.uname() n'existe pas sous Windows (worker du portable)
    if nom == "mesure_gpu":
        res = {"machine": machine}
        smi = shutil.which("nvidia-smi")
        if not smi:
            res.update(ok=False, cause="nvidia-smi absent sur %s" % machine)
        else:
            r = subprocess.run([smi, "--query-gpu=name,memory.total,memory.used,memory.free,driver_version",
                                "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=30)
            if r.returncode != 0 or not r.stdout.strip():
                res.update(ok=False, cause="nvidia-smi code %d : %s" % (r.returncode, (r.stderr or r.stdout).strip()[-200:]))
            else:
                nomg, total, utilise, libre, pilote = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")]
                res.update(ok=True, gpu=nomg, total_mio=int(float(total)), utilise_mio=int(float(utilise)),
                           libre_mio=int(float(libre)), pilote=pilote)
        print(json.dumps(res, ensure_ascii=False))
        return (Completed if res.get("ok") else Failed)(message=json.dumps(res, ensure_ascii=False))
    if nom == "presence":
        res = {"machine": machine, "home": HOME, "python": sys.version.split()[0]}
        print(json.dumps(res, ensure_ascii=False))
        return Completed(message=json.dumps(res, ensure_ascii=False))
    return Failed(message=json.dumps({"machine": machine, "cause": "étape %r inconnue sur ce worker" % nom}, ensure_ascii=False))


def lancer_sur(file, nom, parametres=None, delai=300):
    """Envoie une étape à la file d'une machine du pool « eau » (deployment etape/<file>) et rend (ok, dict du message)."""
    from prefect.deployments import run_deployment
    fr = run_deployment("etape/%s" % file, parameters={"nom": nom, "parametres": parametres or {}}, timeout=delai, poll_interval=3)
    etat = fr.state
    try:
        donnees = json.loads(etat.message or "{}")
    except ValueError:
        donnees = {"message": etat.message}
    if not etat.is_final():
        donnees.setdefault("cause", "pas fini après %d s (état %s) : worker de la file %s absent ou occupé" % (delai, etat.type.value, file))
    return bool(etat.is_completed()), donnees


# ---------------------------------------------------------------- ressources (VPS, tour, portables, Claude, RunPod)
@task(name="ressources")
def releve_ressources(conf: dict) -> dict:
    from prefect.client.orchestration import get_client
    out = {}
    with get_client(sync_client=True) as client:
        for nom, r in conf.get("ressources", {}).items():
            d = dict(r)
            d["en_ligne"], d["cause"] = False, None
            pool = r.get("pool")
            if pool:
                try:
                    workers = client.read_workers_for_work_pool(pool)
                    # Pool « eau » partagé : seul le worker de cette machine compte (r["worker"]).
                    en_ligne = [w.name for w in workers if str(getattr(w.status, "value", w.status)).upper() == "ONLINE"
                                and (not r.get("worker") or w.name == r["worker"])]
                    d["en_ligne"] = bool(en_ligne)
                    d["workers"] = en_ligne
                    if not en_ligne:
                        d["cause"] = "pool Prefect « %s » : worker %s pas en ligne" % (pool, r.get("worker") or "")
                except Exception as e:   # pool absent : dit tel quel
                    d["cause"] = "pool Prefect « %s » absent (%s)" % (pool, type(e).__name__)
            elif r.get("cli"):
                d["en_ligne"] = os.path.exists(os.path.expanduser(r["cli"]))
                if not d["en_ligne"]:
                    d["cause"] = "%s introuvable" % r["cli"]
            if pool:
                try:
                    d["charge_pct"], d["coeurs"] = charge_eau(EAU_JSON, nom)
                except Exception as e:
                    d["cause_charge"] = "eau.json : %s" % str(e)[:80]
            if d.get("charge_pct") is None and r.get("node_exporter"):
                try:
                    d["charge_pct"], d["coeurs"] = charge_node_exporter(r["node_exporter"])
                except Exception as e:
                    d["cause_charge"] = "node_exporter %s : %s" % (r["node_exporter"], str(e)[:80])
            if r.get("depense"):
                d["ok_ocyan"] = os.path.exists(os.path.expanduser(r.get("fichier_ok", "~/.config/empire-ia/ok_depense_absent")))
                d["compte_present"] = os.path.exists(os.path.expanduser(r.get("fichier_cle", "~/.config/empire/absent")))
                if not d["compte_present"]:
                    d["en_ligne"], d["cause"] = False, "compte pas créé (dépense : OK d'Ocyan d'abord)"
            out[nom] = d
    tour = out.get("tour")
    if tour and tour.get("en_ligne"):
        ok, g = lancer_sur(tour.get("file") or tour["pool"], "mesure_gpu", delai=180)
        tour["gpu"] = g
        # La mémoire « suffit » seulement quand un vrai travail SAM 2 / MatAnyone 2 / ProPainter y a tourné sans manque de
        # mémoire (etat/flux_reel/gpu_essais.json, écrit par le lot 19). Aucun seuil inventé.
        essais = lire_json(os.path.join(ETAT, "gpu_essais.json"), {}) or {}
        tour["gpu_ok"] = bool(ok and essais and all(v.get("ok") for v in essais.values()))
        tour["cause_gpu"] = (g.get("cause") if not ok else
                             "GPU lu (%s, %s Mio libres sur %s) ; aucun essai réel de SAM 2, MatAnyone 2, ProPainter encore (lot 19)"
                             % (g.get("gpu"), g.get("libre_mio"), g.get("total_mio")))
    return out


def etat_claude():
    """Dernier appel réussi de Claude Code (logs/claude.jsonl) : preuve sans dépenser un appel."""
    f = os.path.join(E, "logs/claude.jsonl")
    dernier = None
    try:
        with open(f, encoding="utf-8") as fh:
            for ligne in fh:
                try:
                    j = json.loads(ligne)
                except ValueError:
                    continue
                if j.get("ok") or j.get("statut") in ("ok", "succes", "success"):
                    dernier = j.get("ts") or j.get("fin") or j.get("debut") or dernier
    except OSError:
        return None
    return dernier


# ---------------------------------------------------------------- le flux
@flow(name="reel", log_prints=True)
def reel(comptes: list[str] | None = None, date: str | None = None):
    comptes = comptes or COMPTES
    jour = date or maintenant().strftime("%Y-%m-%d")
    conf = lire_json(RESSOURCES, {}) or {}
    res = {"jour": jour, "debut": maintenant().isoformat(timespec="seconds"), "comptes": comptes, "etapes": [], "muscles": 3}
    ress = releve_ressources(conf)
    res["ressources"] = ress
    print("== Ressources (une seule réserve, règle « eau » : chaque machine au même % de sa capacité)")
    for nom, r in sorted(ress.items()):
        print("  %-9s %-13s %s%s" % (nom, "EN SERVICE" if r.get("en_ligne") else "PAS EN SERVICE",
                                     ("charge %.0f %% ; " % r["charge_pct"]) if r.get("charge_pct") is not None else "",
                                     r.get("cause") or ", ".join(r.get("workers") or []) or r.get("role", "")))
    pointer("reel-ressources", any(r.get("en_ligne") for r in ress.values()))
    claude_dernier = etat_claude()
    res["claude_dernier_appel_reussi"] = claude_dernier
    print("== Étapes de la chaîne (ordre de fabrication d'un Reel)")
    entree_ok = True
    for e in ETAPES:
        ou, raison = choisir(e["type"], ress)
        if e["appel"] is None:
            statut, cause = "PAS EN SERVICE", "appel pas encore branché au flux ; le lot %s le branche" % e["lot"]
        elif not entree_ok:
            statut, cause = "NON LANCÉE", "l'étape précédente n'a rien produit"
        elif ou is None:
            statut, cause = "PAS EN SERVICE", raison
        else:
            statut, cause = "EN SERVICE", raison
        entree_ok = entree_ok and statut == "EN SERVICE"
        ligne = {"n": e["n"], "nom": e["nom"], "titre": e["titre"], "statut": statut, "cause": cause, "lot": e["lot"],
                 "ressource": ou, "placement": raison, "modules": e["modules"]}
        res["etapes"].append(ligne)
        print("  %2d %-12s %-14s %s | place : %s | modules : %s" % (e["n"], e["nom"], statut, cause, raison, " ; ".join(e["modules"])))
        pointer("reel-%02d-%s" % (e["n"], e["nom"]), statut == "EN SERVICE")
    n_ok = sum(1 for x in res["etapes"] if x["statut"] == "EN SERVICE")
    res["en_service"], res["total"] = n_ok, len(ETAPES)
    res["reel_produit"] = False
    res["fin"] = maintenant().isoformat(timespec="seconds")
    ecrire_json(os.path.join(ETAT, "%s.json" % jour), res)
    ecrire_json(os.path.join(ETAT, "dernier.json"), res)
    pointer("reel-bout-en-bout", res["reel_produit"])
    msg = "chaîne : %d étapes sur %d en service ; Reel produit : %s" % (n_ok, len(ETAPES), "oui" if res["reel_produit"] else "non")
    print("== " + msg)
    return (Completed if res["reel_produit"] else Failed)(message=msg)


# ---------------------------------------------------------------- essais sans réseau
def tester():
    ko = []
    ress = {
        "vps": {"pool": "vps", "en_ligne": True, "charge_pct": 80.0, "types": ["cpu", "saas"]},
        "tour": {"pool": "tour", "en_ligne": True, "charge_pct": 20.0, "types": ["cpu", "gpu"], "gpu_a_mesurer": True, "gpu_ok": False},
        "portable": {"pool": "portable", "en_ligne": False, "types": ["cpu"], "cause": "pas de worker"},
        "runpod": {"pool": "runpod", "en_ligne": True, "types": ["gpu"], "depense": True, "ok_ocyan": False, "charge_pct": 0.0},
        "claude": {"cli": "~/.local/bin/claude", "en_ligne": True, "types": ["llm"]},
    }
    ou, _ = choisir("cpu", ress)
    if ou != "tour":
        ko.append("eau_cpu_va_au_moins_charge:%s" % ou)
    ress["tour"]["charge_pct"] = 90.0
    ress["vps"]["charge_pct"] = 20.0
    ou, _ = choisir("cpu", ress)
    if ou != "vps":
        ko.append("eau_bascule_vers_vps:%s" % ou)
    ou, cause = choisir("gpu", ress)
    if ou is not None or "OK d'Ocyan" not in cause or "mémoire GPU" not in cause:
        ko.append("gpu_sans_mesure_ni_ok_refuse:%s" % cause)
    ress["runpod"]["ok_ocyan"] = True
    ou, _ = choisir("gpu", ress)
    if ou != "runpod":
        ko.append("gpu_va_a_runpod_apres_ok:%s" % ou)
    ress["tour"]["gpu_ok"] = True
    ress["tour"]["charge_pct"] = 10.0
    ou, _ = choisir("gpu", ress)
    if ou != "tour":
        ko.append("gpu_reste_sur_la_tour_si_memoire_ok:%s" % ou)
    ou, _ = choisir("llm", ress)
    if ou != "claude":
        ko.append("llm_par_claude_code:%s" % ou)
    if sum(1 for e in ETAPES if e["type"] == "llm") != 2 or len(ETAPES) != 10:
        ko.append("etapes")
    for t in (adapter_texte, juger, ecrire_dm):
        if t.cache_policy is not INPUTS:
            ko.append("cache_%s" % t.name)
    print("FLUX_OK" if not ko else "FLUX_KO " + " ".join(ko))
    return 0 if not ko else 3


def lancer(date=None):
    """Appelé par Hermes (tâche cron « chaine-reel-lancer », sans modèle). Le flux s'exécute dans ce processus et
    s'enregistre au serveur Prefect de la tour (PREFECT_API_URL) ; ses étapes lourdes partent aux workers."""
    try:
        etat = reel(date=date, return_state=True)
    except Exception as e:  # le flux n'a pas pu tourner : Hermes le dit tel quel (code 1 = avis d'échec)
        print("CHAÎNE REEL : PANNE avant la fin : %s : %s" % (type(e).__name__, str(e)[:300]))
        return 1
    print("CHAÎNE REEL : " + (etat.message or etat.type.value))
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if sys.argv[1:2] == ["--lancer"]:
        sys.exit(lancer(sys.argv[2] if len(sys.argv) > 2 else None))
    print("usage : flux_reel.py --tester | --lancer [AAAA-MM-JJ]  (lancé chaque jour par Hermes)")
    sys.exit(2)
