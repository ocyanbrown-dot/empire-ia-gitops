#!/usr/bin/env python3
"""Capteur de preuve du répartiteur : combien de processus de sessions Claude Code tournent hors de Nomad.

C'est une mesure, pas un mur (Ocyan 20/12 1:30 AM ET, route dorée) : rien n'est tué ni refusé.

Lu dans /proc, toutes les 15 s, par le job Nomad system repartiteur-capteur ; écrit pour le collecteur textfile de
node_exporter :
- empire_repartiteur_processus_hors_nomad : processus lancés par l'outil Bash d'une session (descendants d'un shell
  « bash -c source …/shell-snapshots/snapshot-… ») qui ne sont pas passés par `route-nomad lance`. Le lanceur
  lui-même et les trois petites commandes de la réécriture (mktemp, cat, rm) ne comptent pas ; une commande lancée
  sur place par la route de secours compte (elle est sous route-nomad mais hors Nomad).
- empire_repartiteur_sessions_hors_nomad : processus Claude Code hors du cgroup nomad.slice (session lancée à la main).
- empire_repartiteur_commandes_total{route="nomad|secours"} : compteurs de route-nomad (~/.local/state/route-nomad).
- empire_repartiteur_capteur_horodatage_secondes : battement du capteur.
"""
import os
import sys
import time

MARQUE_SHELL = "/shell-snapshots/snapshot-"
REECRITURE = {"mktemp", "cat", "rm"}


def lire(pid, quoi):
    try:
        with open(f"/proc/{pid}/{quoi}", "rb") as f:
            return f.read()
    except OSError:
        return b""


def table(proc="/proc"):
    """{pid: (ppid, comm, cmdline, cgroup)} de tous les processus visibles."""
    t = {}
    for nom in os.listdir(proc):
        if not nom.isdigit():
            continue
        stat = lire(nom, "stat").decode("utf-8", "replace")
        if not stat:
            continue
        fin = stat.rfind(")")
        comm = stat[stat.find("(") + 1:fin]
        champs = stat[fin + 2:].split()
        t[int(nom)] = (int(champs[1]), comm, lire(nom, "cmdline").replace(b"\0", b" ").decode("utf-8", "replace"),
                       lire(nom, "cgroup").decode("utf-8", "replace"))
    return t


def compter(t):
    enfants = {}
    for pid, (ppid, *_r) in t.items():
        enfants.setdefault(ppid, []).append(pid)

    def est_claude(pid):
        return "claude" in t[pid][1] or "/claude" in t[pid][2].split(" ", 1)[0]

    shells = [p for p, v in t.items() if v[2].startswith(("/bin/bash -c source ", "bash -c source ", "/usr/bin/bash -c source "))
              and MARQUE_SHELL in v[2] and v[0] in t and est_claude(v[0])]
    hors = 0
    for s in shells:
        pile = [(e, True) for e in enfants.get(s, [])]
        while pile:
            pid, direct = pile.pop()
            ppid, comm, cmd, _cg = t[pid]
            if "route-nomad" in cmd:  # le lanceur : on regarde sous lui (route de secours)
                pile += [(e, False) for e in enfants.get(pid, [])]
                continue
            if direct and comm in REECRITURE:
                continue
            hors += 1
            pile += [(e, False) for e in enfants.get(pid, [])]
    sessions = sum(1 for p, v in t.items() if est_claude(p) and "nomad.slice" not in v[3]
                   and not (v[0] in t and est_claude(v[0]) and t[v[0]][3] == v[3]))
    return hors, sessions


def compteurs(dossier):
    r = {}
    for route in ("nomad", "secours"):
        try:
            r[route] = int(open(os.path.join(dossier, route)).read().strip() or 0)
        except (OSError, ValueError):
            r[route] = 0
    return r


def texte(hors, sessions, cpt, maintenant):
    lignes = [
        "# HELP empire_repartiteur_processus_hors_nomad Processus de l'outil Bash des sessions Claude Code hors Nomad.",
        "# TYPE empire_repartiteur_processus_hors_nomad gauge",
        f"empire_repartiteur_processus_hors_nomad {hors}",
        "# HELP empire_repartiteur_sessions_hors_nomad Processus Claude Code hors du cgroup nomad.slice.",
        "# TYPE empire_repartiteur_sessions_hors_nomad gauge",
        f"empire_repartiteur_sessions_hors_nomad {sessions}",
        "# HELP empire_repartiteur_commandes_total Commandes passées par route-nomad, par route.",
        "# TYPE empire_repartiteur_commandes_total counter",
    ]
    lignes += [f'empire_repartiteur_commandes_total{{route="{k}"}} {v}' for k, v in sorted(cpt.items())]
    lignes += ["# HELP empire_repartiteur_capteur_horodatage_secondes Battement du capteur.",
               "# TYPE empire_repartiteur_capteur_horodatage_secondes gauge",
               f"empire_repartiteur_capteur_horodatage_secondes {int(maintenant)}"]
    return "\n".join(lignes) + "\n"


def ecrire(chemin, contenu):
    tmp = chemin + ".tmp"
    with open(tmp, "w") as f:
        f.write(contenu)
    os.chmod(tmp, 0o644)
    os.replace(tmp, chemin)


def main(argv):
    sortie = argv[1] if len(argv) > 1 else "/var/lib/prometheus/node-exporter/repartiteur.prom"
    etat = argv[2] if len(argv) > 2 else "/home/godadmin/.local/state/route-nomad"
    pas = float(os.environ.get("CAPTEUR_PAS", "15"))
    while True:
        hors, sessions = compter(table())
        ecrire(sortie, texte(hors, sessions, compteurs(etat), time.time()))
        if os.environ.get("CAPTEUR_UNE_FOIS"):
            return 0
        time.sleep(pas)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
