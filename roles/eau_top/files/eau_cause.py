#!/usr/bin/env python3
"""Cause de la charge d'une machine (règle « eau », Ocyan 17/12 13:22) : QUI consomme le CPU, intégré sur 30 minutes.

Colle seulement. La mesure est celle de systemd lui-même (comptabilité CPU des cgroups, active par défaut en cgroup v2) :
  - unités en cours : propriété CPUUsageNSec (systemctl show), différence entre deux relevés de la même invocation ;
  - unités terminées : message « unit resources » que systemd écrit au journal à chaque fin d'unité
    (MESSAGE_ID=ae8f7b866b0347b9af31fe1c80b127c0, champ CPU_USAGE_NSEC). Rien n'échappe : les scopes courts
    (tâches de Hermes, sessions cron) et les passages d'ansible-pull y sont tous.
  - services système terminés : leur fin est au journal système, fermé à godadmin ; leur temps reste dans le cgroup
    system.slice (le noyau reporte le temps d'un enfant retiré sur son parent), et les minuteries parties les nomment.
Le total de la machine vient de /proc/stat (comme node_exporter). Différence = « hors unités » (noyau, processus hors
cgroup d'unité), détaillée en temps pris par l'hyperviseur (steal) et interruptions. Un instantané `ps` ne voit que l'instant ; ceci donne la part réelle de chaque consommateur.

  eau_cause.py --machine vps        relevé, écrit etat/eau_cause_<machine>.txt et .json (fenêtre 30 min)
  eau_cause.py --tester             essai sans systemd ; imprime CAUSE_OK
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
CACHE = os.path.join(HOME, ".cache", "empire-ia")
MSG_RESSOURCES = "ae8f7b866b0347b9af31fe1c80b127c0"
FENETRE = 1800  # secondes
GARDER = 40     # relevés gardés (un toutes les 5 min = un peu plus de 3 h)
RE_SUFFIXE = re.compile(r"[0-9a-f]{8,}|\d+")


def groupe(unite):
    """Nom stable d'un groupe d'unités : les numéros et identifiants changent à chaque invocation."""
    g = RE_SUFFIXE.sub("*", unite)
    return re.sub(r"(\*[-_.@]?)+\*", "*", g)


def lancer(argv):
    r = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    return r.stdout


def unites_actives(user):
    base = ["systemctl"] + (["--user"] if user else [])
    sortie = lancer(base + ["list-units", "--type=service,scope", "--state=active,activating,deactivating,reloading",
                                 "--no-legend", "--plain"])
    # user@N.service contient toutes les unités utilisateur : le compter en plus les compterait deux fois.
    noms = [l.split()[0] for l in sortie.splitlines() if l.strip() and not l.split()[0].startswith("user@")]
    res = {}
    for i in range(0, len(noms), 80):
        bloc = lancer(base + ["show", "-p", "Id", "-p", "CPUUsageNSec", "-p", "ActiveEnterTimestampMonotonic"]
                      + noms[i:i + 80])
        res.update(lire_show(bloc))
    return res


def lire_show(texte):
    res, cur = {}, {}
    for ligne in texte.splitlines() + [""]:
        if not ligne.strip():
            if cur.get("Id") and cur.get("CPUUsageNSec", "").isdigit():
                res[cur["Id"]] = [int(cur["CPUUsageNSec"]), cur.get("ActiveEnterTimestampMonotonic", "")]
            cur = {}
            continue
        k, _, v = ligne.partition("=")
        cur[k] = v
    return res


def fins_journal(user, depuis_s):
    argv = ["journalctl"] + (["--user"] if user else []) + [
        "-q", "--no-pager", "-o", "json", "-S", f"-{int(depuis_s)}s", f"MESSAGE_ID={MSG_RESSOURCES}"]
    return lire_journal(lancer(argv), user)


def lire_journal(texte, user):
    fins = []
    for ligne in texte.splitlines():
        try:
            e = json.loads(ligne)
        except ValueError:
            continue
        # Journal système : seulement ses unités (UNIT) ; les fins d'unités utilisateur (USER_UNIT) y figurent aussi
        # et sont lues par journalctl --user : les prendre ici les compterait deux fois.
        unite = e.get("USER_UNIT") if user else (None if e.get("USER_UNIT") else e.get("UNIT"))
        if unite and unite.startswith("user@"):
            continue
        cpu = e.get("CPU_USAGE_NSEC")
        if unite and isinstance(cpu, str) and cpu.isdigit():
            fins.append((int(e.get("__REALTIME_TIMESTAMP", "0")) / 1e6, unite, int(cpu)))
    return fins


MODES = ("user", "nice", "system", "idle", "iowait", "irq", "softirq", "steal", "guest", "guest_nice")


def lire_stat(ligne):
    """Secondes par mode depuis la ligne « cpu » de /proc/stat (format du noyau, man 5 proc)."""
    v = [int(x) for x in ligne.split()[1:]]
    return {m: v[i] / os.sysconf("SC_CLK_TCK") for i, m in enumerate(MODES) if i < len(v)}


def occupe(modes):
    # Occupé = tout sauf idle et iowait (comme node_exporter). guest et guest_nice sont déjà inclus dans user et nice
    # (man 5 proc) : ils ne sont pas ajoutés une deuxième fois.
    return sum(v for m, v in modes.items() if m not in ("idle", "iowait", "guest", "guest_nice"))


def proc_stat():
    with open("/proc/stat") as f:
        return lire_stat(f.readline())


def usage_cgroup(nom):
    """Secondes CPU cumulées d'un cgroup v2, unités terminées comprises (le noyau les reporte sur le parent)."""
    try:
        with open(f"/sys/fs/cgroup/{nom}/cpu.stat") as f:
            for ligne in f:
                k, _, v = ligne.partition(" ")
                if k == "usage_usec":
                    return int(v) / 1e6
    except OSError:
        return None
    return None


def departs_minuteries():
    """Dernier départ (secondes epoch) de chaque minuterie système et l'unité qu'elle lance."""
    noms = [l.split()[0] for l in lancer(["systemctl", "list-units", "--type=timer", "--all", "--no-legend",
                                          "--plain"]).splitlines() if l.strip()]
    if not noms:
        return {}
    return lire_minuteries(lancer(["systemctl", "show", "--timestamp=unix", "-p", "Unit", "-p", "LastTriggerUSec"]
                                  + noms))


def lire_minuteries(texte):
    res, cur = {}, {}
    for ligne in texte.splitlines() + [""]:
        if not ligne.strip():
            t = cur.get("LastTriggerUSec", "")
            if cur.get("Unit") and t.startswith("@") and t[1:].isdigit():
                res[cur["Unit"]] = int(t[1:])
            cur = {}
            continue
        k, _, v = ligne.partition("=")
        cur[k] = v
    return res


def lire_pression(texte):
    """Secondes cumulées d'attente d'un fichier /proc/pressure/<ressource> (PSI du noyau, Documentation/accounting/
    psi.rst) : some = au moins une tâche attendait, full = toutes attendaient. Une ligne absente n'est pas inventée."""
    res = {}
    for ligne in texte.splitlines():
        champs = ligne.split()
        if not champs or champs[0] not in ("some", "full"):
            continue
        for c in champs[1:]:
            k, _, v = c.partition("=")
            if k == "total" and v.isdigit():
                res[champs[0]] = int(v) / 1e6
    return res


def pression(proc="/proc"):
    res = {}
    for ressource in ("io", "cpu", "memory"):
        try:
            with open(os.path.join(proc, "pressure", ressource)) as f:
                res[ressource] = lire_pression(f.read())
        except OSError:
            pass
    return res


def bloques(proc="/proc"):
    """Processus en attente non interruptible (état D, le plus souvent le disque) : ils comptent dans load1 sans
    prendre de CPU. Instantané au moment du relevé."""
    res = []
    for nom in os.listdir(proc):
        if not nom.isdigit():
            continue
        try:
            with open(os.path.join(proc, nom, "stat")) as f:
                ligne = f.read()
        except OSError:
            continue
        debut, fin = ligne.find("("), ligne.rfind(")")
        if debut < 0 or fin < 0:
            continue
        if ligne[fin + 1:].split()[:1] == ["D"]:
            res.append((int(nom), ligne[debut + 1:fin]))
    return sorted(res)


def charge(proc="/proc"):
    with open(os.path.join(proc, "loadavg")) as f:
        return float(f.read().split()[0])


def releve():
    modes = proc_stat()
    return {"t": time.time(), "mono": time.monotonic(), "occupe_s": occupe(modes), "modes": modes,
            "coeurs": os.cpu_count() or 1, "sys": unites_actives(False), "user": unites_actives(True),
            "system_slice_s": usage_cgroup("system.slice"), "pression": pression()}


def attente(ancien, neuf, duree, capacite):
    """Temps d'attente sur la fenêtre (coordination 18/12 17:19Z : la tour montrait load1 176 % pour 24 % de CPU).
    iowait en part de la capacité (comme le CPU) ; PSI en part du temps réel (définition du noyau)."""
    res = {}
    mv, mn = ancien.get("modes") or {}, neuf.get("modes") or {}
    if "iowait" in mv and "iowait" in mn:
        res["iowait_pct"] = round(100 * (mn["iowait"] - mv["iowait"]) / capacite, 1)
    pv, pn = ancien.get("pression") or {}, neuf.get("pression") or {}
    for ressource in ("io", "cpu", "memory"):
        for genre in ("some", "full"):
            a, b = (pv.get(ressource) or {}).get(genre), (pn.get(ressource) or {}).get(genre)
            if a is not None and b is not None and b >= a:
                res[f"{ressource}_{genre}_pct"] = round(100 * (b - a) / duree, 1)
    return res


def calculer(ancien, neuf, fins):
    """Secondes CPU par groupe entre deux relevés. fins = [(t, unité, cpu_ns, portée)] terminées dans la fenêtre."""
    par = {}
    dans_system_slice = [0.0]

    def ajouter(unite, ns, portee):
        if ns <= 0:
            return
        if portee == "sys" and unite != "init.scope" and not unite.startswith("session-"):
            dans_system_slice[0] += ns / 1e9
        g = groupe(unite)
        d = par.setdefault(g, {"cpu_s": 0.0, "invocations": 0, "portee": portee})
        d["cpu_s"] += ns / 1e9
        d["invocations"] += 1

    for portee in ("sys", "user"):
        vieux = ancien[portee]
        for unite, (ns, debut) in neuf[portee].items():
            if unite in vieux and vieux[unite][1] == debut:
                ajouter(unite, ns - vieux[unite][0], portee)
            elif debut.isdigit() and int(debut) / 1e6 >= ancien.get("mono", float("inf")):
                # Invocation née dans la fenêtre (absente du relevé d'avant, ou relancée depuis) : tout compte.
                # Née avant sans figurer au relevé d'avant : part inconnue, rien n'est inventé.
                ajouter(unite, ns, portee)
    deja = set()
    for t, unite, ns, portee in sorted(fins):
        if t < ancien["t"]:
            continue
        vieux = ancien[portee].get(unite)
        if vieux and (portee, unite) not in deja:
            # La première fin après l'ancien relevé est celle de l'invocation qui tournait alors : sa part d'avant la
            # fenêtre y était déjà comptée. Les fins suivantes sont des invocations nées dans la fenêtre.
            ns -= vieux[0]
            deja.add((portee, unite))
        ajouter(unite, ns, portee)
    duree = neuf["t"] - ancien["t"]
    capacite = duree * neuf["coeurs"]
    total = neuf["occupe_s"] - ancien["occupe_s"]
    attribue = sum(d["cpu_s"] for d in par.values())
    # Services système terminés dans la fenêtre : leur fin est écrite au journal système, que godadmin ne lit pas.
    # Le cgroup system.slice garde leur temps (le noyau le reporte sur le parent) : la différence est leur part.
    systeme_termine = None
    if ancien.get("system_slice_s") is not None and neuf.get("system_slice_s") is not None:
        systeme_termine = max(0.0, neuf["system_slice_s"] - ancien["system_slice_s"] - dans_system_slice[0])
        attribue += systeme_termine
    lignes = sorted(par.items(), key=lambda kv: -kv[1]["cpu_s"])
    # Part du total qui n'est le travail d'aucun service : temps pris par l'hyperviseur (steal) et interruptions.
    mv, mn = ancien.get("modes"), neuf.get("modes")
    detail = {}
    if mv and mn:
        for nom, modes in (("steal", ("steal",)), ("interruptions", ("irq", "softirq"))):
            detail[nom] = round(100 * sum(mn.get(m, 0) - mv.get(m, 0) for m in modes) / capacite, 1)
    return {"duree_s": round(duree), "coeurs": neuf["coeurs"], "total_pct": round(100 * total / capacite, 1),
            "attente": attente(ancien, neuf, duree, capacite),
            "hors_unites_pct": round(100 * max(0.0, total - attribue) / capacite, 1), "detail_hors": detail,
            "systeme_termine_pct": None if systeme_termine is None else round(100 * systeme_termine / capacite, 1),
            "lances": sorted(u for u, t in (neuf.get("minuteries") or {}).items() if t >= ancien["t"]),
            "groupes": [{"groupe": g, "portee": d["portee"], "cpu_s": round(d["cpu_s"], 1),
                         "pct": round(100 * d["cpu_s"] / capacite, 2), "invocations": d["invocations"]}
                        for g, d in lignes]}


# Fils du noyau : ils ne sont dans aucune unité systemd (cgroup racine) et forment le gros de « hors unités ».
RE_NOYAU = re.compile(r"^(kworker|kswapd|ksoftirqd|kcompactd|khugepaged|kthreadd|rcu_|migration|cpuhp|irq/|watchdog|"
                      r"kauditd|khungtaskd|writeback|oom_reaper|ksmd|kblockd|jbd2|kdmflush|scsi_|loop\d|xfs|ext4|napi/|"
                      r"idle_inject|kintegrityd|kthrotld|kstrp|zswap|psimon|ipv6_addrconf|mm_percpu_wq|netns|inet_frag)")
RE_PRC = re.compile(r"^PRC \S+ \d+ \S+ \S+ \d+ (\d+) \((.*)\) \S (\d+) (\d+) (\d+) (?:\S+ ){6}(\d+) ([yn])\s*$")


def lire_atop_prc(texte):
    """Lignes « atop -r -P PRC » (Atoptool/atop) -> processus triés par CPU (utime + stime, en s), fils du noyau marqués.
    Seules les lignes de processus comptent (isproc y) : un fil (n) est déjà dans son processus. Les fils du noyau par
    processeur (kworker/u4:2, ksoftirqd/0...) sont regroupés sous leur préfixe."""
    par = {}
    for ligne in texte.splitlines():
        m = RE_PRC.match(ligne)
        if not m or m.group(7) != "y":
            continue
        nom, hz = m.group(2), int(m.group(3)) or 100
        noyau = bool(RE_NOYAU.match(nom))
        if noyau and "/" in nom:
            nom = nom.split("/")[0] + "/*"
        d = par.setdefault(nom, {"nom": nom, "cpu_s": 0.0, "noyau": noyau})
        d["cpu_s"] += (int(m.group(4)) + int(m.group(5))) / hz
    out = sorted(par.values(), key=lambda d: -d["cpu_s"])
    for d in out:
        d["cpu_s"] = round(d["cpu_s"], 1)
    return out


def atop_fenetre(debut, fin, dossier="/var/log/atop"):
    """Processus de la fenêtre [debut, fin] lus dans le journal d'atop du jour (photo par minute, rôle atop) ; None si
    le journal manque ou ne se lit pas. atop -b/-e prennent l'heure locale."""
    journal = os.path.join(dossier, time.strftime("atop_%Y%m%d", time.localtime(fin)))
    if not os.access(journal, os.R_OK) or not shutil.which("atop"):
        return None
    b = time.strftime("%H:%M", time.localtime(debut))
    if time.localtime(debut).tm_mday != time.localtime(fin).tm_mday:
        b = "00:00"  # fenêtre à cheval sur minuit : seule la part du jour du journal est lue
    e = time.strftime("%H:%M", time.localtime(fin))
    try:
        sortie = subprocess.run(["atop", "-r", journal, "-b", b, "-e", e, "-P", "PRC"], capture_output=True, text=True,
                                timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return lire_atop_prc(sortie) or None


def ligne_pointe(r, quand, plafond, garder=6):
    """Une ligne datée quand le travail des services (total moins steal) d'une fenêtre courte dépasse le plafond, avec
    les groupes d'unités qui l'ont pris ; None sinon. Pour les pointes que la fenêtre de 30 min lisse (eau, 18/12)."""
    steal = (r.get("detail_hors") or {}).get("steal", 0.0)
    services = round(r["total_pct"] - steal, 1)
    if services <= plafond:
        return None
    tete = ", ".join(f"{g['groupe']} {g['pct']:.1f} %" for g in r["groupes"][:garder])
    return (f"{quand}  services {services} % (plafond {plafond} %)  steal {steal} %  hors unités {r['hors_unites_pct']} %"
            f"  fenêtre {r['duree_s'] // 60} min : {tete}")


def ecrire_pointe(machine, ligne, garder=300):
    chemin = os.path.join(ETAT, f"eau_pointes_{machine}.txt")
    lignes = []
    if os.path.exists(chemin):
        with open(chemin) as f:
            lignes = [l.rstrip("\n") for l in f if l.strip()]
    lignes = (lignes + [ligne])[-garder:]
    with open(chemin, "w") as f:
        f.write("\n".join(lignes) + "\n")


def texte(machine, quand, r, plafond):
    out = [f"CAUSE DE LA CHARGE, {machine}, relevé {quand} (comptabilité CPU de systemd, fenêtre {r['duree_s'] // 60} min,"
           f" {r['coeurs']} cœurs)", "",
           f"  CPU occupé de la machine : {r['total_pct']} % de sa capacité (plafond VPS {plafond} %)",
           f"  hors unités (noyau, divers) : {r['hors_unites_pct']} %"]
    d = r.get("detail_hors") or {}
    if d:
        # 18/12 : steal 57 % pour 16.7 % hors unités : le steal n'est pas une part de « hors unités ». Il est dans le total, et
        # le temps compté à chaque service peut l'inclure (le service attendait le processeur que l'hyperviseur gardait).
        out.append(f"  pris par l'hyperviseur (steal) : {d['steal']} % de la capacité, dans le total ci-dessus ; le temps"
                   f" des services ci-dessous peut l'inclure. Interruptions (irq, softirq) : {d['interruptions']} %")
    if r.get("systeme_termine_pct") is not None:
        out.append(f"  services système terminés dans la fenêtre : {r['systeme_termine_pct']} %"
                   + (f" (minuteries parties : {', '.join(r['lances'])})" if r.get("lances") else ""))
    a = r.get("attente") or {}
    if a or r.get("charge_load1") is not None:
        # Charge (load1) = tâches qui tournent + tâches bloquées (état D). Écart charge / CPU = attente, pas calcul.
        morceaux = []
        if r.get("charge_load1") is not None:
            morceaux.append(f"load1 {r['charge_load1']:.2f} ({100 * r['charge_load1'] / r['coeurs']:.0f} % de {r['coeurs']} cœurs)")
        if "iowait_pct" in a:
            morceaux.append(f"iowait {a['iowait_pct']} % de la capacité")
        out.append("  charge : " + ", ".join(morceaux))
        for ressource, nom in (("io", "attente du disque"), ("cpu", "attente du processeur"),
                               ("memory", "attente de la mémoire")):
            if f"{ressource}_some_pct" in a:
                full = a.get(f"{ressource}_full_pct")
                out.append(f"  {nom} (PSI, part du temps) : au moins une tâche {a[f'{ressource}_some_pct']} %"
                           + (f", toutes {full} %" if full is not None else ""))
    if r.get("bloques") is not None:
        b = r["bloques"]
        out.append(f"  processus bloqués (état D) au relevé : {len(b)}"
                   + (" : " + ", ".join(f"{c} ({p})" for p, c in b[:15]) if b else ""))
    at = r.get("atop")
    if at and at.get("processus"):
        cap = at["capacite_s"]
        noyau = sum(x["cpu_s"] for x in at["processus"] if x["noyau"])
        out += ["", f"  processus les plus lourds (journal atop, même fenêtre, photo par minute) ; fils du noyau :"
                    f" {100 * noyau / cap:.1f} % de la capacité"]
        for x in at["processus"][:12]:
            out.append(f"  {100 * x['cpu_s'] / cap:9.2f}  {x['cpu_s']:6.1f}  {x['nom']}" + (" (noyau)" if x["noyau"] else ""))
    out += ["",
           "  % capacité  CPU s   fois  portée  groupe d'unités"]
    for g in r["groupes"][:30]:
        out.append(f"  {g['pct']:9.2f}  {g['cpu_s']:6.1f}  {g['invocations']:5d}  {g['portee']:6s}  {g['groupe']}")
    return "\n".join(out) + "\n"


def passage(machine, plafond):
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(ETAT, exist_ok=True)
    chemin = os.path.join(CACHE, f"eau_cause_releves_{machine}.jsonl")
    neuf = releve()
    neuf_minuteries = departs_minuteries()
    anciens = []
    if os.path.exists(chemin):
        with open(chemin) as f:
            for l in f:
                try:
                    anciens.append(json.loads(l))
                except ValueError:
                    pass
    anciens = [a for a in anciens if a.get("coeurs") and neuf["t"] - a["t"] < 4 * 3600]
    with open(chemin, "w") as f:
        for a in (anciens + [neuf])[-GARDER:]:
            f.write(json.dumps(a) + "\n")
    # Relevé de référence : le plus ancien qui reste dans la fenêtre de 30 min (au moins 4 min d'écart).
    ref = [a for a in anciens if 240 <= neuf["t"] - a["t"] <= FENETRE + 120]
    quand = time.strftime("%d/%m %H:%M", time.localtime(neuf["t"]))
    if not ref:
        print("CAUSE_ATTENTE : premier relevé, la fenêtre se remplit")
        return 0
    ancien = ref[0]
    fins = [(t, u, ns, "sys") for t, u, ns in fins_journal(False, neuf["t"] - ancien["t"] + 5)]
    fins += [(t, u, ns, "user") for t, u, ns in fins_journal(True, neuf["t"] - ancien["t"] + 5)]
    r = calculer(ancien, dict(neuf, minuteries=neuf_minuteries), fins)
    r["quand"] = quand
    r["machine"] = machine
    r["charge_load1"] = charge()
    r["bloques"] = bloques()
    processus = atop_fenetre(ancien["t"], neuf["t"])
    if processus:
        r["atop"] = {"processus": processus[:40], "capacite_s": (neuf["t"] - ancien["t"]) * neuf["coeurs"]}
    with open(os.path.join(ETAT, f"eau_cause_{machine}.json"), "w") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ETAT, f"eau_cause_{machine}.txt"), "w") as f:
        f.write(texte(machine, quand, r, plafond))
    # Pointe des 5 dernières minutes (relevé précédent, toutes les 5 min) : la fenêtre de 30 min la lisse.
    court = [a for a in anciens if 240 <= neuf["t"] - a["t"] <= 420]
    if court:
        dernier = court[-1]
        r5 = calculer(dernier, dict(neuf, minuteries=neuf_minuteries), [f for f in fins if f[0] >= dernier["t"]])
        ligne = ligne_pointe(r5, quand, plafond)
        if ligne:
            ecrire_pointe(machine, ligne)
    print(f"CAUSE_OK {machine} {r['total_pct']} %")
    return 0


def tester():
    assert groupe("hermes-worker-kanban-t_f267ba55-run-420.scope") == "hermes-worker-kanban-t_*-run-*.scope", \
        groupe("hermes-worker-kanban-t_f267ba55-run-420.scope")
    assert groupe("session-29017.scope") == "session-*.scope"
    show = "Id=a.service\nCPUUsageNSec=2000000000\nActiveEnterTimestampMonotonic=5\n\nId=b.scope\nCPUUsageNSec=[not set]\n"
    assert lire_show(show) == {"a.service": [2000000000, "5"]}
    j = json.dumps({"USER_UNIT": "empire-gitops.service", "CPU_USAGE_NSEC": "300000000000",
                    "__REALTIME_TIMESTAMP": "1500000000"})
    assert lire_journal(j, True) == [(1500.0, "empire-gitops.service", 300000000000)]
    assert lire_journal(j, False) == []  # une fin d'unité utilisateur lue dans le journal système n'est pas comptée
    ancien = {"t": 1000.0, "mono": 100.0, "occupe_s": 0.0, "coeurs": 2,
              "sys": {"x.service": [10_000_000_000, "1"]},
              "user": {"y.service": [5_000_000_000, "2"], "relance.service": [600_000_000_000, "3"]}}
    neuf = {"t": 2800.0, "occupe_s": 900.0, "coeurs": 2,
            "sys": {"x.service": [70_000_000_000, "1"], "neuve.scope": [4_000_000_000, "500000000"],
                    "ancienne.service": [99_000_000_000, "50000000"]}, "user": {}}
    fins = [(1500.0, "empire-gitops.service", 300_000_000_000, "user"),
            (2000.0, "y.service", 25_000_000_000, "user"), (900.0, "vieux.service", 9_000_000_000, "user"),
            (1200.0, "relance.service", 601_000_000_000, "user"), (2500.0, "relance.service", 2_000_000_000, "user")]
    r = calculer(ancien, neuf, fins)
    g = {x["groupe"]: x for x in r["groupes"]}
    assert g["empire-gitops.service"]["cpu_s"] == 300.0
    assert g["x.service"]["cpu_s"] == 60.0
    assert g["y.service"]["cpu_s"] == 20.0  # 25 s au total, dont 5 s avant la fenêtre
    assert "vieux.service" not in g and "ancienne.service" not in g
    assert g["neuve.scope"]["cpu_s"] == 4.0
    assert g["relance.service"]["cpu_s"] == 3.0  # 1 s de la vieille invocation + 2 s de la nouvelle
    assert r["total_pct"] == 25.0 and r["hors_unites_pct"] == round(100 * 513 / 3600, 1)
    assert r["detail_hors"] == {}  # relevé ancien sans modes : rien d'inventé
    hz = os.sysconf("SC_CLK_TCK")
    m = lire_stat(f"cpu  {100*hz} {10*hz} {50*hz} {900*hz} {5*hz} {2*hz} {3*hz} {40*hz} {7*hz} 0")
    assert m["steal"] == 40 and m["guest"] == 7 and occupe(m) == 205  # guest déjà dans user, idle et iowait exclus
    ancien["modes"] = {"steal": 10.0, "irq": 1.0, "softirq": 1.0}
    neuf["modes"] = {"steal": 370.0, "irq": 19.0, "softirq": 19.0}
    assert calculer(ancien, neuf, fins)["detail_hors"] == {"steal": 10.0, "interruptions": 1.0}
    # x.service (60 s) et neuve.scope (4 s) sont dans system.slice ; 100 s de plus = un service système terminé.
    ancien["system_slice_s"], neuf["system_slice_s"] = 1000.0, 1164.0
    neuf["minuteries"] = {"empire-gitops-racine.service": 1500, "vieille.service": 900}
    r = calculer(ancien, neuf, fins)
    assert r["systeme_termine_pct"] == round(100 * 100 / 3600, 1) and r["lances"] == ["empire-gitops-racine.service"]
    assert r["hors_unites_pct"] == round(100 * 413 / 3600, 1)
    assert lire_minuteries("Unit=a.service\nLastTriggerUSec=@1734460407\n\nUnit=b.service\nLastTriggerUSec=\n") \
        == {"a.service": 1734460407}
    print("CAUSE_OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", required=True)
    ap.add_argument("--plafond", type=float, default=25)
    a = ap.parse_args()
    sys.exit(passage(a.machine, a.plafond))
