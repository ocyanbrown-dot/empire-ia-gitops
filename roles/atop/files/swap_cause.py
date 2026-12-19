#!/usr/bin/env python3
"""Cause du swap plein, lue dans l'historique d'atop, puis swap vidé une fois (Ocyan 18/12 14:03Z, sudo).

Colle seulement des outils officiels : atopsar et atop -P PRM (Atoptool/atop, paquet Ubuntu) et /proc.
1. Quand le swap s'est rempli : atopsar -m de chaque journal atop (swptotal, swpfree), par demi-heure.
2. Qui tenait la mémoire à ce moment : atop -P PRM (mémoire résidente et swap de chaque processus).
3. Qui tient le swap maintenant : VmSwap de /proc/<pid>/status.
4. Avec --appliquer : swapoff -a puis swapon -a, une seule fois (marqueur), seulement si le swap est plein
   à plus de --seuil % ET que la RAM disponible dépasse le swap utilisé d'au moins --marge Gio.
   Vider le swap ne supprime rien : les pages reviennent en RAM.
Écrit le rapport sur la sortie standard (le rôle le range dans un fichier lisible par l'utilisateur).
"""
import argparse
import datetime
import os
import re
import subprocess
import sys

UNITES = {"K": 1 / 1024, "M": 1, "G": 1024, "T": 1024 * 1024}
RE_PRM = re.compile(r"^PRM \S+ (\d+) (\S+) (\S+) \d+ (\d+) \((.*?)\) (.*)$")


def mio(v):
    """'15563M' ou '1.2G' -> Mio."""
    m = re.match(r"^([\d.]+)([KMGT]?)$", v)
    if not m:
        return None
    return float(m.group(1)) * UNITES.get(m.group(2) or "M", 1)


def remplissage(texte):
    """Lignes d'atopsar -m -> [(heure, swap utilisé Mio, swap total Mio)]."""
    sortie, i_tot, i_libre = [], None, None
    for ligne in texte.splitlines():
        champs = ligne.split()
        if "swptotal" in champs and "swpfree" in champs:
            i_tot, i_libre = champs.index("swptotal"), champs.index("swpfree")
            continue
        if i_tot is None or not champs or not re.match(r"^\d\d:\d\d:\d\d$", champs[0]):
            continue
        if len(champs) <= max(i_tot, i_libre):
            continue
        tot, libre = mio(champs[i_tot]), mio(champs[i_libre])
        if tot and libre is not None:
            sortie.append((champs[0], tot - libre, tot))
    return sortie


def processus(texte, n=8):
    """Lignes PRM d'atop (man atop, PARSEABLE OUTPUT : état, page, virtuel, résident, texte, 2 croissances,
    2 défauts de page, bibliothèques, données, pile, swap) -> les n plus gros processus : (nom, pid, résident Mio, swap Mio)."""
    vus = {}
    for ligne in texte.splitlines():
        m = RE_PRM.match(ligne)
        if not m:
            continue
        pid, nom, reste = m.group(4), m.group(5), m.group(6).split()
        if len(reste) < 13:
            continue
        try:
            rss, swap = int(reste[3]) / 1024, int(reste[12]) / 1024
        except ValueError:
            continue
        vus[pid] = (nom, pid, rss, swap)
    return sorted(vus.values(), key=lambda p: -(p[2] + p[3]))[:n]


def swap_maintenant(n=10):
    """VmSwap de chaque processus vivant, les n plus gros (Mio)."""
    sortie = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/status", encoding="utf-8", errors="replace") as f:
                st = dict(l.split(":", 1) for l in f if ":" in l)
            kb = int(st.get("VmSwap", "0 kB").split()[0])
            if kb:
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace")
                sortie.append((kb / 1024, pid, st.get("Name", "?").strip(), cmd[:120].strip()))
        except (OSError, ValueError):
            continue
    return sorted(sortie, reverse=True)[:n]


def meminfo():
    with open("/proc/meminfo", encoding="utf-8") as f:
        v = {l.split(":")[0]: int(l.split()[1]) / 1024 for l in f}
    return v["MemTotal"], v["MemAvailable"], v["SwapTotal"] - v["SwapFree"], v["SwapTotal"]


def jours_par_defaut(aujourdhui=None):
    """-> les 3 derniers journaux d'atop (AAAAMMJJ), du plus ancien au plus récent."""
    d = aujourdhui or datetime.date.today()
    return [(d - datetime.timedelta(days=n)).strftime("%Y%m%d") for n in (2, 1, 0)]


def lance(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=300, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def rapport(jours, seuil):
    lignes, plein = [], None
    for jour in jours:
        f = f"/var/log/atop/atop_{jour}"
        if not os.path.exists(f):
            lignes.append(f"  {jour} : pas de journal atop")
            continue
        serie = remplissage(lance(["atopsar", "-r", f, "-m"]))
        lignes.append(f"  {jour} (swap utilisé, toutes les 30 min) :")
        for h, u, t in serie:
            if h[3:5] in ("00", "30") or (plein is None and t and u / t * 100 >= seuil):
                lignes.append(f"    {h}  {u / 1024:5.2f} Gio sur {t / 1024:4.2f} Gio ({u / t * 100 if t else 0:5.1f} %)")
            if plein is None and t and u / t * 100 >= seuil:
                plein = (jour, h, f)
    if plein:
        jour, h, f = plein
        lignes.insert(0, f"Swap plein (>= {seuil:.0f} %) pour la 1re fois : {jour[6:]}/{jour[4:6]} à {h} (heure de la machine)")
        debut = datetime.datetime.strptime(h, "%H:%M:%S") - datetime.timedelta(minutes=30)
        prm = lance(["atop", "-r", f, "-b", debut.strftime("%H:%M"), "-e", h[:5], "-P", "PRM"])
        lignes.append(f"  Plus gros processus dans les 30 min avant ({debut:%H:%M} à {h[:5]}), résident + swap :")
        for nom, pid, rss, swap in processus(prm):
            lignes.append(f"    {nom:<24} pid {pid:>8}  résident {rss / 1024:5.2f} Gio  swap {swap / 1024:5.2f} Gio")
    else:
        lignes.insert(0, f"Swap jamais plein (>= {seuil:.0f} %) dans les journaux atop lus")
    return lignes


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--jours", nargs="+", default=[])
    p.add_argument("--machine", default="la tour")
    p.add_argument("--seuil", type=float, default=90.0)
    p.add_argument("--marge", type=float, default=1.5)
    p.add_argument("--marqueur", default="/var/lib/empire-swap/vide")
    p.add_argument("--appliquer", action="store_true")
    p.add_argument("--tester", action="store_true")
    a = p.parse_args()
    if a.tester:
        return tester()
    print(f"SWAP DE {a.machine.upper()}, relevé {datetime.datetime.now():%d/%m %H:%M:%S}")
    print("\n".join(rapport(a.jours or jours_par_defaut(), a.seuil)))
    print("  Qui tient le swap maintenant (VmSwap de /proc) :")
    for mo, pid, nom, cmd in swap_maintenant():
        print(f"    {mo / 1024:5.2f} Gio  {nom:<16} pid {pid:>8}  {cmd}")
    total, dispo, utilise, stot = meminfo()
    print(f"  Avant : RAM disponible {dispo / 1024:.2f} Gio sur {total / 1024:.2f} ; swap utilisé {utilise / 1024:.2f} Gio sur {stot / 1024:.2f}")
    if os.path.exists(a.marqueur):
        print(f"  Vidage : déjà fait ({open(a.marqueur, encoding='utf-8').read().strip()}), pas refait")
    elif not a.appliquer:
        print("  Vidage : non demandé (lecture seule)")
    elif not stot or utilise / stot * 100 < a.seuil:
        print(f"  Vidage : pas nécessaire (swap sous {a.seuil:.0f} %)")
    elif dispo - utilise < a.marge * 1024:
        print(f"  Vidage : REFUSÉ, RAM disponible insuffisante (il faut swap utilisé + {a.marge} Gio)")
    else:
        r1 = subprocess.run(["swapoff", "-a"], capture_output=True, text=True, check=False)
        r2 = subprocess.run(["swapon", "-a"], capture_output=True, text=True, check=False)
        total, dispo, utilise, stot = meminfo()
        ok = r1.returncode == 0 and r2.returncode == 0
        print(f"  Vidage : {'FAIT' if ok else 'ÉCHEC'} (swapoff {r1.returncode}, swapon {r2.returncode}) {r1.stderr.strip()} {r2.stderr.strip()}")
        print(f"  Après : RAM disponible {dispo / 1024:.2f} Gio ; swap utilisé {utilise / 1024:.2f} Gio sur {stot / 1024:.2f}")
        if ok:
            os.makedirs(os.path.dirname(a.marqueur), exist_ok=True)
            with open(a.marqueur, "w", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now():%d/%m %H:%M}, swap {utilise / 1024:.2f} Gio après\n")
    return 0


def tester():
    s = remplissage("12:00:00 memtotal memfree buffers cached dirty slabmem swptotal swpfree _mem_\n"
                    "12:30:00 15563M 700M 600M 7900M 1M 900M 4095M 4000M\n"
                    "13:00:00 15563M 200M 600M 7900M 1M 900M 4.0G 30M\n")
    if len(s) != 2 or not (90 < s[1][1] / s[1][2] * 100 < 100):
        print("ÉCHEC remplissage", s)
        return 1
    pr = processus("PRM tour 1 2026/12/17 13:00:00 60 42 (clickhouse server) S 4096 9000000 8388608 10 0 0 5 0 1 2 3 2097152 42 y\n"
                   "PRM tour 1 2026/12/17 13:00:00 60 7 (bash) S 4096 1000 1024 10 0 0 5 0 1 2 3 0 7 y\n")
    if pr[0][0] != "clickhouse server" or abs(pr[0][2] - 8192) > 1 or abs(pr[0][3] - 2048) > 1:
        print("ÉCHEC processus", pr)
        return 1
    if mio("1.5G") != 1536 or mio("x") is not None:
        print("ÉCHEC unités")
        return 1
    if len(jours_par_defaut()) != 3:
        print("ÉCHEC jours")
        return 1
    print("SWAP_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
