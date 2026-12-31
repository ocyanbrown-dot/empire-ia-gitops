#!/usr/bin/env python3
"""Rééquilibreur du cluster Nomad : rend à spread le seul pouvoir qui lui manque.

Nomad place les allocations avec spread (réparties au mieux), mais ne REdéplace JAMAIS une allocation déjà en cours
(choix assumé de HashiCorp : spread ne vote qu'au placement ; il n'existe aucun rééquilibreur natif, c'est un manque
reconnu — demandé depuis ~8 ans, issues #1635 et #10039, hors roadmap ; l'Autoscaler change le count/les nœuds, pas
le placement ; l'Enterprise DAS ne fait que du right-size). Résultat : des jobs posés quand la tour avait de la place
y restent pendant que des portables se vident. Le seul mécanisme OFFICIEL pour re-placer une allocation en cours est
manuel : `nomad alloc stop <id>` -> une nouvelle évaluation -> spread la repose sur le meilleur nœud (le plus libre).
Ce module automatise ce geste officiel, prudemment. Modèle de sûreté inspiré de pbd916/nomad-descheduler (MIT), seul
outil dédié existant, mais qui ne dés-empile que plusieurs copies du MÊME groupe sur un nœud (inutile ici : nos jobs
sont distincts, count=1) ; on garde ses garde-fous et on cible en plus la RÉSERVATION par nœud, ce qu'il ne fait pas.

À chaque passage (job périodique nomad/jobs/reequilibreur.nomad.hcl, tour) :
  1. ne fait rien si l'algorithme vivant n'est pas « spread » (rééquilibrer sous binpack n'a aucun sens) ;
  2. lit la réservation CPU de chaque nœud ÉLIGIBLE et prêt ;
  3. si l'écart (plus chargé − moins chargé) est sous le seuil, s'arrête : le cluster est assez équilibré ;
  4. sinon, sur le nœud le plus chargé, choisit UNE allocation vraiment DÉPLAÇABLE (voir est_deplacable) qui
     RENTRE sur le nœud le plus libre sans le surcharger, et qui réduit réellement l'écart ;
  5. en mode OBSERVE (défaut), ne fait que NOMMER ce candidat (déplace rien) ; en mode ACTIF, `nomad alloc stop`
     le candidat (arrêt propre) -> spread le repose ailleurs. UN seul déplacement par passage, avec refroidissement.

GARDE-FOUS DURS (est_deplacable) — ne déplace JAMAIS :
  - un job TABOU (claude-rc, agentgateway/GLM, traefik, Hermes, porte LiteLLM) ;
  - un job qui n'est pas de type « service » (system/batch/sysbatch : minuteries, sondes, lots — ne se « déplacent » pas) ;
  - un job épinglé DUR à un nœud (contrainte node.unique.name) : le rebouger le ramènerait au même endroit = ballottage ;
  - un job qui monte un VOLUME (host_volume/CSI) : ses données vivent sur ce nœud, il ne peut pas les suivre ;
  - un job à DISQUE ÉPHÉMÈRE COLLANT (ephemeral_disk sticky) : Nomad épingle ses données au nœud ;
  - un job en DÉPLOIEMENT en cours (on ne perturbe pas un déroulé) ou aux COMPTES incohérents (groupe en mouvement) ;
  - une allocation non saine, TROP JEUNE (laisser spread se stabiliser), ou récemment déplacée (refroidissement).

La logique de DÉCISION (choisir_deplacement, est_deplacable, ecart_reservation) n'utilise que la bibliothèque standard
et des structures déjà lues : testable hors ligne, sans Nomad ni réseau (tests/test_reequilibreur.py). Les appels à
l'API Nomad sont isolés dans la couche d'entrée/sortie en bas de fichier.
"""
import json
import os
import sys
import time
import urllib.request

# --- réglages (surchargés par l'environnement du job) ---
DENY_DEFAUT = "claude-rc,agentgateway,traefik,hermes,glm,porte-litellm"  # TABOU : jamais touchés
SEUIL_ECART_DEFAUT = 25.0   # points de % de réservation entre le plus et le moins chargé avant d'agir
MARGE_CIBLE_DEFAUT = 10.0   # le nœud d'accueil doit rester sous (100 − marge) % de réservation après l'accueil
COOLDOWN_S_DEFAUT = 3600    # un même job n'est pas redéplacé avant ce délai (anti-ballottage)
MIN_AGE_S_DEFAUT = 900      # une allocation plus jeune que ce délai n'est pas touchée (laisser spread se stabiliser)


# ============================= LOGIQUE DE DÉCISION (pure, testable) =============================

def pct_reserve(reserve, total):
    """% de CPU réservé d'un nœud (0 si total nul)."""
    return 100.0 * reserve / total if total else 0.0


def ecart_reservation(noeuds):
    """Écart (points de %) entre le nœud éligible le plus chargé et le moins chargé. 0 si < 2 nœuds éligibles."""
    elig = [n for n in noeuds if n.get("eligible") and n.get("statut") == "ready" and n.get("total")]
    if len(elig) < 2:
        return 0.0
    pcts = [pct_reserve(n["reserve"], n["total"]) for n in elig]
    return max(pcts) - min(pcts)


def est_deplacable(job, alloc, denylist, maintenant=0.0, min_age_s=0):
    """(ok, raison) : une allocation est déplaçable seulement si toutes les gardes dures passent.

    `job` : {id, type, contraintes:[{attribute,value}], volumes:bool, ephemere_collant:bool, en_deploiement:bool,
             count_incoherent:bool}. `alloc` : {id, job_id, sain:bool, cree_a:epoch_s|None}.
    `denylist` : itérable de sous-chaînes ; si l'une est dans job['id'] (casse ignorée), le job est TABOU.
    `min_age_s` : si > 0 et alloc['cree_a'] connu, refuse une allocation plus jeune que ce délai (anti-ballottage).
    """
    jid = (job.get("id") or "").lower()
    for motif in denylist:
        if motif and motif.lower() in jid:
            return False, "TABOU (%s)" % motif
    if job.get("type") != "service":
        return False, "type %r (pas 'service')" % job.get("type")
    for c in job.get("contraintes") or []:
        attr = (c.get("attribute") or "")
        if "node.unique.name" in attr or "unique.id" in attr:
            return False, "épinglé dur à un nœud (node.unique.name) : reviendrait au même endroit"
    if job.get("volumes"):
        return False, "monte un volume (données locales, ne peut pas suivre)"
    if job.get("ephemere_collant"):
        return False, "disque éphémère collant (sticky) : données épinglées au nœud"
    if job.get("en_deploiement"):
        return False, "déploiement en cours : on ne perturbe pas un déroulé"
    if job.get("count_incoherent"):
        return False, "comptes incohérents (groupe en mouvement)"
    if not alloc.get("sain", True):
        return False, "allocation non saine"
    if min_age_s and alloc.get("cree_a"):
        age = maintenant - alloc["cree_a"]
        if age < min_age_s:
            return False, "allocation trop jeune (%ds < min %ds) : laisser spread se stabiliser" % (int(age), int(min_age_s))
    return True, "déplaçable"


def choisir_deplacement(noeuds, allocs_par_noeud, jobs, denylist,
                        cooldown=None, maintenant=0.0, cooldown_s=COOLDOWN_S_DEFAUT,
                        seuil_ecart=SEUIL_ECART_DEFAUT, marge=MARGE_CIBLE_DEFAUT, min_age_s=0):
    """Choisit AU PLUS un déplacement, ou None si rien à faire.

    Renvoie None, raison  OU  dict{alloc_id, job_id, de, vers, cpu, nouvel_ecart, raison}.
    - `noeuds` : liste de {id, nom, reserve, total, eligible, statut}.
    - `allocs_par_noeud` : {node_id: [{id, job_id, cpu, sain, cree_a}]}.
    - `jobs` : {job_id: {id, type, contraintes, volumes, ephemere_collant, en_deploiement, count_incoherent}}.
    Choisit, sur le nœud le plus chargé, le plus GROS alloc déplaçable qui RENTRE sur le nœud le plus libre sous la
    marge ET qui laisse le plus libre moins chargé que ne l'était le plus chargé (déplacement qui améliore vraiment).
    """
    cooldown = cooldown or {}
    elig = [n for n in noeuds if n.get("eligible") and n.get("statut") == "ready" and n.get("total")]
    if len(elig) < 2:
        return None, "moins de 2 nœuds éligibles"
    chaud = max(elig, key=lambda n: pct_reserve(n["reserve"], n["total"]))
    froid = min(elig, key=lambda n: pct_reserve(n["reserve"], n["total"]))
    pct_chaud = pct_reserve(chaud["reserve"], chaud["total"])
    pct_froid = pct_reserve(froid["reserve"], froid["total"])
    if chaud["id"] == froid["id"] or (pct_chaud - pct_froid) < seuil_ecart:
        return None, "équilibré (écart %.0f < seuil %.0f)" % (pct_chaud - pct_froid, seuil_ecart)

    plafond_froid = froid["total"] * (1.0 - marge / 100.0)
    candidats = []
    for a in allocs_par_noeud.get(chaud["id"], []):
        job = jobs.get(a.get("job_id"), {"id": a.get("job_id")})
        ok, raison = est_deplacable(job, a, denylist, maintenant=maintenant, min_age_s=min_age_s)
        if not ok:
            continue
        dernier = cooldown.get(a.get("job_id"))
        if dernier is not None and (maintenant - dernier) < cooldown_s:
            continue  # déplacé récemment : on le laisse se stabiliser (anti-ballottage)
        cpu = a.get("cpu") or 0
        # rentre sur le nœud froid sans dépasser la marge ?
        if froid["reserve"] + cpu > plafond_froid:
            continue
        # après déplacement, le froid reste-t-il MOINS chargé que ne l'était le chaud ? (sinon on ne gagne rien)
        pct_froid_apres = pct_reserve(froid["reserve"] + cpu, froid["total"])
        if pct_froid_apres >= pct_chaud:
            continue
        candidats.append((cpu, pct_froid_apres, a, job))
    if not candidats:
        return None, "aucun alloc déplaçable ne rentre sur le nœud le plus libre (%s)" % froid["nom"]
    # le plus gros d'abord (libère le plus la tour) ; à égalité, celui qui laisse le froid le plus bas
    cpu, pct_apres, a, job = max(candidats, key=lambda c: (c[0], -c[1]))
    return {
        "alloc_id": a["id"], "job_id": a["job_id"], "cpu": cpu,
        "de": chaud["nom"], "vers": froid["nom"],
        "nouvel_ecart": round(pct_apres - pct_froid, 1),
        "raison": "%s (%d MHz) : %s %.0f%% -> %s, libère la tour" % (a["job_id"], cpu, chaud["nom"], pct_chaud, froid["nom"]),
    }, "candidat"


# ============================= COUCHE ENTRÉE/SORTIE (Nomad, métriques) =============================

def _api(base, chemin, timeout=15):
    with urllib.request.urlopen(base + chemin, timeout=timeout) as r:
        return json.load(r)


def algorithme_vivant(base):
    try:
        return (_api(base, "/v1/operator/scheduler/configuration").get("SchedulerConfig") or {}).get("SchedulerAlgorithm")
    except Exception:
        return None


def lire_etat_cluster(base, maintenant=None):
    """Lit nœuds, allocations en cours par nœud, et jobs. Renvoie (noeuds, allocs_par_noeud, jobs)."""
    noeuds, allocs_par_noeud, jobs = [], {}, {}
    for stub in _api(base, "/v1/nodes"):
        nid = stub["ID"]
        try:
            n = _api(base, "/v1/node/%s" % nid)
        except Exception:
            continue
        res = n.get("NodeResources") or {}
        total = ((res.get("Cpu") or {}).get("CpuShares")) or ((res.get("Cpu") or {}).get("TotalCpuShares")) or 0
        noeuds.append({
            "id": nid, "nom": n.get("Name"), "total": total, "reserve": 0,
            "eligible": n.get("SchedulingEligibility") == "eligible",
            "statut": n.get("Status"),
        })
    maintenant = maintenant if maintenant is not None else time.time()
    running_par_job = {}
    # resources=true est OBLIGATOIRE : sans lui, la liste /v1/allocations n'inclut PAS AllocatedResources,
    # donc chaque cpu vaudrait 0 et le module croirait le cluster toujours équilibré (no-op silencieux).
    alloc_list = _api(base, "/v1/allocations?resources=true")
    for stub in alloc_list:
        if stub.get("ClientStatus") != "running":
            continue
        nid = stub.get("NodeID")
        ar = (stub.get("AllocatedResources") or {})
        cpu = 0
        for tname, t in ((ar.get("Tasks")) or {}).items():
            cpu += ((t.get("Cpu") or {}).get("CpuShares")) or 0
        # réservation du nœud = somme des allocs en cours
        for nd in noeuds:
            if nd["id"] == nid:
                nd["reserve"] += cpu
        ct = stub.get("CreateTime") or 0
        cree_a = (ct / 1e9) if ct else None  # CreateTime est en nanosecondes epoch
        a = {"id": stub["ID"], "job_id": stub.get("JobID"), "cpu": cpu,
             "sain": _alloc_saine(stub), "cree_a": cree_a}
        allocs_par_noeud.setdefault(nid, []).append(a)
        jid = stub.get("JobID")
        running_par_job[jid] = running_par_job.get(jid, 0) + 1
        if jid not in jobs:
            jobs[jid] = _lire_job(base, jid)
    # cohérence des comptes : si le nombre voulu diffère du nombre en cours, le groupe bouge -> on n'y touche pas
    for jid, j in jobs.items():
        cd = j.get("count_desire")
        j["count_incoherent"] = (cd is not None and cd != running_par_job.get(jid, 0))
    return noeuds, allocs_par_noeud, jobs


def _alloc_saine(stub):
    ds = stub.get("DeploymentStatus")
    if ds is not None and ds.get("Healthy") is False:
        return False
    return True


def _lire_job(base, jid):
    vide = {"id": jid, "type": None, "contraintes": [], "volumes": False,
            "ephemere_collant": False, "en_deploiement": False, "count_desire": None}
    try:
        j = _api(base, "/v1/job/%s" % jid)
    except Exception:
        return vide
    contraintes = list(j.get("Constraints") or [])
    volumes = False
    collant = False
    count_desire = 0
    for tg in j.get("TaskGroups") or []:
        contraintes += list(tg.get("Constraints") or [])
        count_desire += tg.get("Count") or 0
        if tg.get("Volumes"):           # host_volume ET CSI apparaissent sous TaskGroup.Volumes
            volumes = True
        if (tg.get("EphemeralDisk") or {}).get("Sticky"):
            collant = True
        for t in tg.get("Tasks") or []:
            contraintes += list(t.get("Constraints") or [])
            if t.get("VolumeMounts"):
                volumes = True
    en_deploiement = False
    try:
        dep = _api(base, "/v1/job/%s/deployment" % jid)
        if isinstance(dep, dict) and dep.get("Status") in ("running", "pending", "initializing"):
            en_deploiement = True
    except Exception:
        pass
    return {
        "id": jid, "type": j.get("Type"),
        "contraintes": [{"attribute": c.get("LTarget"), "value": c.get("RTarget")} for c in contraintes],
        "volumes": volumes, "ephemere_collant": collant,
        "en_deploiement": en_deploiement, "count_desire": count_desire,
    }


def arreter_alloc(base, alloc_id):
    req = urllib.request.Request(base + "/v1/allocation/%s/stop" % alloc_id, method="POST", data=b"")
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


def ecrire_metriques(chemin, ecart, actif, deplacements, candidat, spread_actif=1):
    if not chemin:
        return
    lignes = [
        "# HELP empire_reequilibreur_ecart_pct Écart de réservation CPU (points de %) entre nœud le plus et le moins chargé.",
        "# TYPE empire_reequilibreur_ecart_pct gauge",
        "empire_reequilibreur_ecart_pct %.1f" % ecart,
        "# HELP empire_reequilibreur_spread_actif 1 si l'algorithme vivant de Nomad est spread, 0 sinon (binpack revenu).",
        "# TYPE empire_reequilibreur_spread_actif gauge",
        "empire_reequilibreur_spread_actif %d" % (1 if spread_actif else 0),
        "# HELP empire_reequilibreur_actif 1 si le module déplace réellement, 0 en observation.",
        "# TYPE empire_reequilibreur_actif gauge",
        "empire_reequilibreur_actif %d" % (1 if actif else 0),
        "# HELP empire_reequilibreur_deplacements Déplacements effectués à ce passage.",
        "# TYPE empire_reequilibreur_deplacements gauge",
        "empire_reequilibreur_deplacements %d" % deplacements,
        "# HELP empire_reequilibreur_candidat_present 1 si une allocation déplaçable est bloquée sur un nœud chaud.",
        "# TYPE empire_reequilibreur_candidat_present gauge",
        "empire_reequilibreur_candidat_present %d" % (1 if candidat else 0),
        "# HELP empire_reequilibreur_passage_horodatage Dernier passage (epoch).",
        "# TYPE empire_reequilibreur_passage_horodatage gauge",
        "empire_reequilibreur_passage_horodatage %d" % int(time.time()),
    ]
    if candidat:
        lignes += [
            "# HELP empire_reequilibreur_candidat Un candidat de déplacement a été trouvé (1).",
            "# TYPE empire_reequilibreur_candidat gauge",
            'empire_reequilibreur_candidat{job="%s",de="%s",vers="%s"} 1' % (candidat["job_id"], candidat["de"], candidat["vers"]),
        ]
    # Sur place : le dossier du collecteur textfile appartient à root, seul le fichier est à l'utilisateur
    # (même motif que delais.py) — impossible de créer un .tmp voisin dans un dossier root, donc pas de tmp+rename.
    try:
        with open(chemin, "w") as f:
            f.write("\n".join(lignes) + "\n")
    except OSError:
        pass


def charger_cooldown(chemin):
    try:
        with open(chemin) as f:
            return json.load(f)
    except Exception:
        return {}


def sauver_cooldown(chemin, cooldown):
    if not chemin:
        return
    try:
        with open(chemin, "w") as f:
            json.dump(cooldown, f)
    except Exception:
        pass


def main():
    base = os.environ.get("NOMAD_ADDR", "http://127.0.0.1:4646").rstrip("/")
    actif = os.environ.get("REEQ_ACTIF", "non").strip().lower() in ("1", "oui", "true", "yes")
    denylist = [s.strip() for s in os.environ.get("REEQ_DENYLIST", DENY_DEFAUT).split(",") if s.strip()]
    seuil = float(os.environ.get("REEQ_SEUIL_ECART", SEUIL_ECART_DEFAUT))
    marge = float(os.environ.get("REEQ_MARGE_CIBLE", MARGE_CIBLE_DEFAUT))
    cooldown_s = int(os.environ.get("REEQ_COOLDOWN_S", COOLDOWN_S_DEFAUT))
    min_age_s = int(os.environ.get("REEQ_MIN_AGE_S", MIN_AGE_S_DEFAUT))
    textfile = os.environ.get("REEQ_TEXTFILE", "")
    etat = os.environ.get("REEQ_ETAT", "")

    algo = algorithme_vivant(base)
    if algo != "spread":
        print("[reequilibreur] algorithme vivant=%r != spread : rien à faire (le rééquilibrage suppose spread)." % algo)
        ecrire_metriques(textfile, 0.0, actif, 0, None, spread_actif=0)
        return 0

    maintenant = time.time()
    noeuds, allocs_par_noeud, jobs = lire_etat_cluster(base, maintenant=maintenant)
    ecart = ecart_reservation(noeuds)
    cooldown = charger_cooldown(etat) if etat else {}
    choix, raison = choisir_deplacement(noeuds, allocs_par_noeud, jobs, denylist,
                                        cooldown=cooldown, maintenant=maintenant, cooldown_s=cooldown_s,
                                        seuil_ecart=seuil, marge=marge, min_age_s=min_age_s)
    print("[reequilibreur] écart=%.0f pts ; %s" % (ecart, raison))
    if not choix:
        ecrire_metriques(textfile, ecart, actif, 0, None)
        return 0

    print("[reequilibreur] candidat : %s" % choix["raison"])
    if not actif:
        print("[reequilibreur] MODE OBSERVE : aucun déplacement effectué (déplacerait l'alloc %s)." % choix["alloc_id"])
        ecrire_metriques(textfile, ecart, actif, 0, choix)
        return 0

    code = arreter_alloc(base, choix["alloc_id"])
    print("[reequilibreur] ACTIF : alloc %s arrêtée (HTTP %s) -> spread la replace sur %s." % (choix["alloc_id"], code, choix["vers"]))
    cooldown[choix["job_id"]] = maintenant
    sauver_cooldown(etat, cooldown)
    ecrire_metriques(textfile, ecart, actif, 1, choix)
    return 0


if __name__ == "__main__":
    sys.exit(main())
