#!/usr/bin/env python3
"""Où part le temps entre un commit et son application (Ocyan 15:11 « pk chaque étape prend autant de temps »).

Appelé après chaque passage ansible-pull (ExecStopPost). Lit dans le clone que ansible-pull a fait :
  - l'heure du commit (git log),
  - la note « ci » posée par la 3e barrière GitHub (git notes : début des barrières, durée du lint et de Molecule,
    heure où « valide » a avancé),
et ajoute une ligne à ~/empire-ia/etat/delais.txt seulement quand un nouveau commit a été appliqué.
Aussi : etat/rythme.txt (une ligne courte, ancienne preuve gardée) et le compte des modules relancé.

  delais.py <clone> <code de sortie> [compte_modules.py]
  delais.py --tester
"""
import datetime
import json
import os
import re
import subprocess
import sys
import time

ETAT = os.path.expanduser("~/empire-ia/etat")
# Anti-glissement (Ocyan 17/12 17:15 « ce que je veux c'est que ça glisse pas ») : chaque commit appliqué devient aussi
# une mesure Prometheus, lue par node_exporter (collecteur textfile officiel) puis par le Prometheus de la tour.
# Le fichier est créé par le rôle node_exporter (root) et appartient à l'utilisateur ; on l'écrit sur place.
TEXTFILE = "/var/lib/prometheus/node-exporter/empire_gitops.prom"
OBJECTIF_S = 300  # objectif d'Ocyan : un commit vert appliqué en moins de 5 min
# Métriques DORA (délai de changement, fréquence de déploiement), coordination 17/12 22:02Z : histogramme Prometheus
# officiel du délai « valide » -> appliqué ; p50/p95 = histogram_quantile, déploiements par heure = increase(..[1h]).
SEUILS_S = (60, 120, 180, 300, 600, 1200, 1800, 3600)


def iso(t):
    return datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))


def ligne(commit, cree, note, applique, code):
    """-> texte d'une ligne de delais.txt. note = texte de la note ci (peut être vide)."""
    h = lambda d: d.astimezone().strftime("%H:%M:%S")  # noqa: E731
    morceaux = ["commit %s créé %s" % (commit, h(cree))]
    m = dict(re.findall(r"(\S+?)=(\S+)", note or ""))
    if "barrieres_debut" in m and "valide" in m:
        deb, val = iso(m["barrieres_debut"]), iso(m["valide"])
        morceaux.append("attente avant barrières %d s" % (deb - cree).total_seconds())
        morceaux.append("barrières %d s (%s)" % ((val - deb).total_seconds(),
                        ", ".join("%s %s" % (k, v) for k, v in m.items() if k not in ("barrieres_debut", "valide"))))
        morceaux.append("valide %s" % h(val))
        morceaux.append("de valide à appliqué %d s" % (applique - val).total_seconds())
    else:
        morceaux.append("barrières : note absente")
    morceaux.append("appliqué %s, total %d s, code de sortie %s" % (h(applique), (applique - cree).total_seconds(), code))
    return " | ".join(morceaux)


def duree_valide_applique(cree, note, applique):
    """-> secondes entre « valide a avancé » et l'application ; sans note, depuis la création du commit (plus sévère)."""
    m = dict(re.findall(r"(\S+?)=(\S+)", note or ""))
    depart = iso(m["valide"]) if "valide" in m else cree
    return max(0, int((applique - depart).total_seconds()))


def metriques(etat_compteurs, secondes, applique_ts, code):
    """Met à jour les compteurs (dict) et renvoie le texte au format d'exposition Prometheus."""
    c = etat_compteurs
    c["appliques"] = int(c.get("appliques", 0)) + 1
    c["sous_objectif"] = int(c.get("sous_objectif", 0)) + (1 if secondes <= OBJECTIF_S else 0)
    seaux = c.setdefault("seaux", {})
    for s in SEUILS_S:
        seaux[str(s)] = int(seaux.get(str(s), 0)) + (1 if secondes <= s else 0)
    c["somme_s"] = int(c.get("somme_s", 0)) + int(secondes)
    c["dernier_s"], c["dernier_ts"] = int(secondes), int(applique_ts)
    c["dernier_code"] = int(code) if str(code).isdigit() else -1
    return rendu(c)


def passage(c, fin_ts, code):
    """Module 16 : chaque passage terminé (complet ou rapide, sauf 75 = verrou pris, rien fait) met à jour ses compteurs.
    Le code vient de systemd ($EXIT_STATUS de l'unité), jamais d'ansible-pull lui-même. Renvoie le texte complet."""
    c["passages"] = int(c.get("passages", 0)) + 1
    c["passage_fin"] = int(fin_ts)
    c["passage_code"] = int(code) if str(code).isdigit() else -1
    if c["passage_code"] == 0:
        c["passages_reussis"] = int(c.get("passages_reussis", 0)) + 1
        c["passage_reussi_fin"] = int(fin_ts)
    return rendu(c)


def strategie(env=None):
    """-> stratégie d'Ansible du passage : celle du fichier d'activation de Mitogen (EnvironmentFile de l'unité), sinon
    la stratégie normale d'Ansible. Mitogen niveau 5 (19/12) : sans elle, aucun gain de Mitogen n'est lisible."""
    env = os.environ if env is None else env
    return env.get("ANSIBLE_STRATEGY") or "linear"


def cout_par_strategie(c, strat, cpu, duree):
    """Garde le dernier coût (CPU, durée) d'un passage pour chaque stratégie ; le gain de Mitogen se lit dans
    Prometheus : 1 - duree{strategie="mitogen_linear"} / duree{strategie="linear"}. Renvoie le texte complet."""
    if cpu is not None:
        c.setdefault("cpu_par_strategie", {})[strat] = cpu
    if duree is not None:
        c.setdefault("duree_par_strategie", {})[strat] = int(duree)
    return rendu(c)


def synchro(c, fin_ts, applique, valide):
    """Module 16, état « en synchro » (OpenGitOps, principe 4 : réconcilié en continu ; Flux : condition Ready quand la
    dernière révision appliquée est la dernière tentée) : la machine porte le dernier commit de « valide » ET le dernier
    passage est sorti à 0. Lu chaque minute par la minuterie rapide, même quand rien de neuf n'arrive (code 75).
    Pendant qu'un commit est appliqué, l'heure ne bouge plus : le SLO rougit si l'application dépasse 6 min."""
    if applique and applique == valide and int(c.get("passage_code", -1)) == 0:
        c["synchro_fin"] = int(fin_ts)
    return rendu(c)


def reprise(c, code):
    """Même commit rejoué : un passage réussi efface l'échec du premier, sinon GitopsPassageEnEchec reste en feu jusqu'au
    commit suivant (31/12 : code 2 à 09:15Z, 0 à 09:30Z, alerte encore là à 10:26Z). Le commit n'est ni recompté ni redaté."""
    if "dernier_code" in c and str(code) == "0":
        c["dernier_code"] = 0
    return rendu(c)


def lire_synchro(clone, branche):
    """-> (commit appliqué dans le clone, commit de la branche sur GitHub) ; chaîne vide si illisible."""
    g = lambda *a: subprocess.run(["git", "-C", clone] + list(a), capture_output=True, text=True, timeout=60)  # noqa: E731
    try:
        applique = g("rev-parse", "HEAD").stdout.strip()
        valide = g("ls-remote", "origin", "refs/heads/" + branche).stdout.split("\t")[0].strip()
    except (OSError, subprocess.SubprocessError):
        return "", ""
    return applique, valide


def cout_passage(unite, lire=None):
    """-> (secondes de CPU, secondes écoulées) du passage, lues dans la comptabilité cgroup de systemd de l'unité
    (CPUUsageNSec : contrôleur ansible ET modules exécutés sur le VPS ; ExecStopPost tourne encore dans le cgroup).
    Coordination 17/12 23:02Z : mesurer ce que coûte au VPS chaque passage, pour choisir où tourne le contrôleur."""
    if not unite:
        return None, None
    if lire is None:
        def lire():
            return subprocess.run(["systemctl", "--user", "show", unite, "-p", "CPUUsageNSec", "-p",
                                   "ExecMainStartTimestampMonotonic"], capture_output=True, text=True, timeout=30).stdout
    try:
        v = dict(x.split("=", 1) for x in lire().split("\n") if "=" in x)
        cpu = int(v["CPUUsageNSec"]) / 1e9
        debut = int(v["ExecMainStartTimestampMonotonic"]) / 1e6
        duree = time.monotonic() - debut if debut > 0 else None
    except (KeyError, ValueError, OSError, subprocess.SubprocessError):
        return None, None
    return round(cpu, 1), (round(duree) if duree else None)


def rendu(c):
    """Texte au format d'exposition Prometheus, depuis les compteurs gardés dans etat/delais_compteurs.json."""
    lignes = []
    if "passage_fin" in c:
        lignes += [
            "# HELP empire_gitops_passages_total Passages ansible-pull terminés (complets et rapides, sauf verrou pris).",
            "# TYPE empire_gitops_passages_total counter",
            "empire_gitops_passages_total %d" % c["passages"],
            "# HELP empire_gitops_passages_reussis_total Passages ansible-pull sortis à 0 (code de systemd).",
            "# TYPE empire_gitops_passages_reussis_total counter",
            "empire_gitops_passages_reussis_total %d" % c.get("passages_reussis", 0),
            "# HELP empire_gitops_passage_fin_timestamp_secondes Heure (epoch) de la fin du dernier passage.",
            "# TYPE empire_gitops_passage_fin_timestamp_secondes gauge",
            "empire_gitops_passage_fin_timestamp_secondes %d" % c["passage_fin"],
            "# HELP empire_gitops_passage_code_sortie Code de sortie (systemd) du dernier passage.",
            "# TYPE empire_gitops_passage_code_sortie gauge",
            "empire_gitops_passage_code_sortie %d" % c["passage_code"],
            "# HELP empire_gitops_passage_reussi_timestamp_secondes Heure (epoch) de la fin du dernier passage sorti à 0.",
            "# TYPE empire_gitops_passage_reussi_timestamp_secondes gauge",
            "empire_gitops_passage_reussi_timestamp_secondes %d" % c.get("passage_reussi_fin", 0),
        ]
    if "passage_cpu_s" in c:
        lignes += [
            "# HELP empire_gitops_passage_cpu_secondes CPU du VPS pris par le dernier passage (cgroup systemd de l'unité).",
            "# TYPE empire_gitops_passage_cpu_secondes gauge",
            "empire_gitops_passage_cpu_secondes %s" % c["passage_cpu_s"],
        ]
    if c.get("duree_par_strategie"):
        lignes += ["# HELP empire_gitops_passage_duree_secondes Durée du dernier passage, par stratégie d'Ansible "
                   "(mitogen_linear ou linear).", "# TYPE empire_gitops_passage_duree_secondes gauge"]
        lignes += ['empire_gitops_passage_duree_secondes{strategie="%s"} %d' % (k, v)
                   for k, v in sorted(c["duree_par_strategie"].items())]
    if c.get("cpu_par_strategie"):
        lignes += ["# HELP empire_gitops_passage_cpu_par_strategie_secondes CPU du dernier passage, par stratégie.",
                   "# TYPE empire_gitops_passage_cpu_par_strategie_secondes gauge"]
        lignes += ['empire_gitops_passage_cpu_par_strategie_secondes{strategie="%s"} %s' % (k, v)
                   for k, v in sorted(c["cpu_par_strategie"].items())]
    if "synchro_fin" in c:
        lignes += [
            "# HELP empire_gitops_synchro_timestamp_secondes Dernière heure (epoch) où la machine portait le dernier commit "
            "de valide avec un dernier passage sorti à 0.",
            "# TYPE empire_gitops_synchro_timestamp_secondes gauge",
            "empire_gitops_synchro_timestamp_secondes %d" % c["synchro_fin"],
        ]
    if "dernier_ts" not in c:  # compteurs d'avant le 17/12 22:40Z : les gauges du commit attendent le prochain commit
        return "\n".join(lignes) + "\n"
    lignes += [
        "# HELP empire_gitops_commits_appliques_total Commits verts appliqués sur la machine.",
        "# TYPE empire_gitops_commits_appliques_total counter",
        "empire_gitops_commits_appliques_total %d" % c["appliques"],
        "# HELP empire_gitops_commits_appliques_sous_5min_total Commits appliqués moins de 5 min après « valide ».",
        "# TYPE empire_gitops_commits_appliques_sous_5min_total counter",
        "empire_gitops_commits_appliques_sous_5min_total %d" % c["sous_objectif"],
        "# HELP empire_gitops_dernier_valide_a_applique_secondes Secondes entre « valide » et l'application, dernier commit.",
        "# TYPE empire_gitops_dernier_valide_a_applique_secondes gauge",
        "empire_gitops_dernier_valide_a_applique_secondes %d" % c["dernier_s"],
        "# HELP empire_gitops_dernier_applique_timestamp_secondes Heure (epoch) du dernier commit appliqué.",
        "# TYPE empire_gitops_dernier_applique_timestamp_secondes gauge",
        "empire_gitops_dernier_applique_timestamp_secondes %d" % c["dernier_ts"],
        "# HELP empire_gitops_dernier_code_sortie Code de sortie du passage qui a appliqué le dernier commit.",
        "# TYPE empire_gitops_dernier_code_sortie gauge",
        "empire_gitops_dernier_code_sortie %d" % c["dernier_code"],
        "# HELP empire_gitops_valide_a_applique_secondes Délai de changement DORA : de « valide » à appliqué.",
        "# TYPE empire_gitops_valide_a_applique_secondes histogram",
    ]
    lignes += ['empire_gitops_valide_a_applique_secondes_bucket{le="%d"} %d' % (s, c["seaux"][str(s)]) for s in SEUILS_S]
    lignes += ['empire_gitops_valide_a_applique_secondes_bucket{le="+Inf"} %d' % c["appliques"],
               "empire_gitops_valide_a_applique_secondes_sum %d" % c["somme_s"],
               "empire_gitops_valide_a_applique_secondes_count %d" % c["appliques"]]
    return "\n".join(lignes) + "\n"


def ecrire_metriques(maj):
    """maj(compteurs) -> texte ; relit et réécrit etat/delais_compteurs.json, puis le fichier lu par node_exporter."""
    chemin_c = os.path.join(ETAT, "delais_compteurs.json")
    try:
        c = json.load(open(chemin_c, encoding="utf-8"))
    except (OSError, ValueError):
        c = {}
    texte = maj(c)
    with open(chemin_c, "w", encoding="utf-8") as f:
        json.dump(c, f)
    with open(os.path.join(ETAT, "empire_gitops.prom"), "w", encoding="utf-8") as f:
        f.write(texte)
    if os.access(TEXTFILE, os.W_OK):  # sur place : le dossier appartient à root, le fichier à l'utilisateur
        with open(TEXTFILE, "w", encoding="utf-8") as f:
            f.write(texte)


def unites_user_metriques(unites, derniers_declenchements):
    """-> texte Prometheus de l'etat des unites systemd de l'utilisateur (systemctl --user). node_exporter ne voit pas
    ces unites : son collecteur systemd ne lit que le bus SYSTEME (DBUS_SYSTEM_BUS_ADDRESS), jamais les gestionnaires
    --user. Mesure [F-27]/[F-19] (rien d'invisible dans Prometheus) : restic-sauvegarde, empire-gitops-tour, etc.
    unites = liste de dicts {unit, active, ...} (systemctl --user list-units --output=json) ;
    derniers_declenchements = {nom_timer: epoch en secondes}."""
    lignes = [
        "# HELP node_user_systemd_unit_state Etat (1) de chaque unite systemd de l'utilisateur (scope user), absente du "
        "collecteur systemd de node_exporter qui ne lit que le bus systeme.",
        "# TYPE node_user_systemd_unit_state gauge",
    ]
    for u in sorted(unites, key=lambda x: x.get("unit", "")):
        nom, etat = u.get("unit", ""), u.get("active", "")
        if nom:
            lignes.append('node_user_systemd_unit_state{name="%s",state="%s",scope="user"} 1' % (nom, etat))
    lignes += [
        "# HELP node_user_systemd_timer_last_trigger_seconds Heure (epoch) du dernier declenchement de chaque minuterie "
        "systemd de l'utilisateur.",
        "# TYPE node_user_systemd_timer_last_trigger_seconds gauge",
    ]
    for nom in sorted(derniers_declenchements):
        lignes.append('node_user_systemd_timer_last_trigger_seconds{name="%s",scope="user"} %d'
                      % (nom, int(derniers_declenchements[nom])))
    return "\n".join(lignes) + "\n"


def unites_user_lire(executer=None):
    """-> (liste d'unites service+timer, {timer: epoch du dernier declenchement}) via systemctl --user. executer est
    injectable pour le test. Renvoie ([], {}) si systemctl --user est injoignable (pas de session user, trop vieux)."""
    if executer is None:
        def executer(args):
            return subprocess.run(["systemctl", "--user", "--no-pager"] + args,
                                  capture_output=True, text=True, timeout=30).stdout
    try:
        brut = executer(["list-units", "--all", "--type=service,timer", "--output=json"])
        unites = json.loads(brut) if brut.strip() else []
    except (OSError, ValueError, subprocess.SubprocessError):
        return [], {}
    declenche = {}
    for u in unites:
        nom = u.get("unit", "") if isinstance(u, dict) else ""
        if not nom.endswith(".timer"):
            continue
        try:
            v = executer(["show", nom, "-p", "LastTriggerUSec", "--value", "--timestamp=unix"]).strip()
        except (OSError, subprocess.SubprocessError):
            continue
        if v.startswith("@"):  # --timestamp=unix : "@1798854720" ; jamais declenche : vide ou "@0"
            try:
                ts = int(v[1:])
            except ValueError:
                ts = 0
            if ts > 0:
                declenche[nom] = ts
    return unites, declenche


def unites_user(lire=None):
    """Ecrit l'etat des unites systemd de l'utilisateur dans le collecteur textfile de node_exporter
    (empire_unites_user.prom, a cote de empire_gitops.prom). Ne leve jamais vers l'appelant : la mesure des delais ne
    doit pas en souffrir. Le dossier appartient a root ; le fichier est touche pour l'utilisateur par le role node_exporter."""
    try:
        unites, declenche = (unites_user_lire() if lire is None else lire())
        texte = unites_user_metriques(unites, declenche)
        os.makedirs(ETAT, exist_ok=True)
        with open(os.path.join(ETAT, "empire_unites_user.prom"), "w", encoding="utf-8") as f:
            f.write(texte)
        cible = "/var/lib/prometheus/node-exporter/empire_unites_user.prom"
        if os.access(cible, os.W_OK):
            with open(cible, "w", encoding="utf-8") as f:
                f.write(texte)
    except (OSError, ValueError, subprocess.SubprocessError, TypeError, KeyError):
        pass  # la mesure des delais ne doit jamais casser a cause des unites user


def principal(clone, code, compte=None):
    g = lambda *a: subprocess.run(["git", "-C", clone] + list(a), capture_output=True, text=True, timeout=60)  # noqa: E731
    os.makedirs(ETAT, exist_ok=True)
    unites_user()  # unites systemd --user invisibles du collecteur systemd
    fin = datetime.datetime.now(datetime.timezone.utc)
    applique, valide = lire_synchro(clone, os.environ.get("GITOPS_BRANCHE", "valide"))
    if str(code) == "75":  # rien de neuf, ou verrou pris : rien appliqué, seul l'état « en synchro » est relu
        ecrire_metriques(lambda cpt: synchro(cpt, fin.timestamp(), applique, valide))
        return 0
    ecrire_metriques(lambda cpt: (passage(cpt, fin.timestamp(), code), synchro(cpt, fin.timestamp(), applique, valide))[1])
    unite = os.environ.get("GITOPS_UNITE", "")
    cpu, duree = cout_passage(unite)
    if cpu is not None:
        strat = strategie()
        ecrire_metriques(lambda cpt: (cpt.__setitem__("passage_cpu_s", cpu), cout_par_strategie(cpt, strat, cpu, duree))[1])
        with open(os.path.join(ETAT, "passages_cpu.txt"), "a", encoding="utf-8") as f:
            f.write("%s %s code %s : %s s de CPU %s en %s s (%s %% d'un cœur), stratégie %s\n" % (
                fin.astimezone().strftime("%d/%m %H:%M:%S"), unite, code, cpu,
                "de " + os.environ["GITOPS_MACHINE"] if os.environ.get("GITOPS_MACHINE") else "du VPS", duree,
                round(100 * cpu / duree) if duree else "?", strat))
    c = g("rev-parse", "--short", "HEAD").stdout.strip()
    dernier = os.path.join(ETAT, "rythme_dernier")
    if not c:
        return 0
    if os.path.exists(dernier) and open(dernier).read().strip() == c:
        ecrire_metriques(lambda cpt: reprise(cpt, code))
        return 0
    g("fetch", "-q", "origin", "refs/notes/ci:refs/notes/ci")
    note = g("notes", "--ref=ci", "show", "HEAD").stdout.strip()
    cree = datetime.datetime.fromtimestamp(int(g("log", "-1", "--format=%ct").stdout.strip()), datetime.timezone.utc)
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    t = ligne(c, cree, note, maintenant, code)
    os.makedirs(ETAT, exist_ok=True)
    with open(os.path.join(ETAT, "delais.txt"), "a", encoding="utf-8") as f:
        f.write("%s %s\n" % (maintenant.astimezone().strftime("%d/%m"), t))
    with open(os.path.join(ETAT, "rythme.txt"), "a", encoding="utf-8") as f:
        f.write("%s commit %s appliqué %d s après sa création (barrières GitHub comprises), code de sortie %s\n"
                % (maintenant.astimezone().strftime("%d/%m %H:%M:%S"), c, (maintenant - cree).total_seconds(), code))
    open(dernier, "w").write(c + "\n")
    ecrire_metriques(lambda cpt: metriques(cpt, duree_valide_applique(cree, note, maintenant),
                                           int(maintenant.timestamp()), code))
    if compte and os.path.exists(compte):
        subprocess.run([sys.executable, compte], capture_output=True, timeout=300)
    return 0


def tester():
    u = datetime.timezone.utc
    cree = datetime.datetime(2026, 12, 17, 14, 42, 50, tzinfo=u)
    app = datetime.datetime(2026, 12, 17, 14, 50, 0, tzinfo=u)
    t = ligne("9cdfd37", cree, "barrieres_debut=2026-12-17T14:42:59Z valide=2026-12-17T14:48:18Z ansible-lint=59s Molecule=246s",
              app, 0)
    ko = [x for x in ("attente avant barrières 9 s", "barrières 319 s", "ansible-lint 59s", "de valide à appliqué 102 s",
                      "total 430 s") if x not in t]
    if "note absente" not in ligne("x", cree, "", app, 0):
        ko.append("sans note")
    note = "barrieres_debut=2026-12-17T14:42:59Z valide=2026-12-17T14:48:18Z"
    if duree_valide_applique(cree, note, app) != 102 or duree_valide_applique(cree, "", app) != 430:
        ko.append("durée valide à appliqué")
    c = {}
    t1 = metriques(c, 102, 1, 0)
    metriques(c, 430, 2, 1)
    t2 = metriques(c, 61, 3, 0)
    if c["appliques"] != 3 or c["sous_objectif"] != 2 or "empire_gitops_commits_appliques_total 1\n" not in t1:
        ko.append("compteurs %s" % c)
    for x in ('_bucket{le="60"} 0', '_bucket{le="120"} 2', '_bucket{le="300"} 2', '_bucket{le="600"} 3',
              '_bucket{le="+Inf"} 3', "_sum 593", "_count 3"):
        if "empire_gitops_valide_a_applique_secondes" + x + "\n" not in t2:
            ko.append("histogramme " + x)
    # Module 16 : un passage en échec ne bouge pas l'heure du dernier passage réussi ; les gauges du commit restent.
    t3 = passage(c, 100, 2)
    t4 = passage(c, 200, 0)
    for x, t in (("empire_gitops_passage_code_sortie 2", t3), ("empire_gitops_passage_reussi_timestamp_secondes 0", t3),
                 ("empire_gitops_passages_total 2", t4), ("empire_gitops_passages_reussis_total 1", t4),
                 ("empire_gitops_passage_reussi_timestamp_secondes 200", t4), ("empire_gitops_dernier_code_sortie 0", t4),
                 ("empire_gitops_dernier_applique_timestamp_secondes 3", t4)):
        if x + "\n" not in t:
            ko.append("passage " + x)
    if "empire_gitops_commits_appliques_total" in passage({}, 5, 0):
        ko.append("passage seul sans commit")
    cpu, duree = cout_passage("x.service", lambda: "CPUUsageNSec=12500000000\nExecMainStartTimestampMonotonic=0\n")
    if cpu != 12.5 or duree is not None or cout_passage("x", lambda: "CPUUsageNSec=[not set]\n") != (None, None):
        ko.append("coût du passage")
    # Module 16, en synchro : seulement si le commit appliqué est celui de valide ET le dernier passage sorti à 0.
    if "synchro" in synchro({}, 9, "a", "a"):
        ko.append("synchro sans passage")
    t5 = synchro(c, 300, "a", "a")
    t6 = synchro(c, 360, "a", "b")
    passage(c, 400, 2)
    t7 = synchro(c, 420, "a", "a")
    for x, t in (("empire_gitops_synchro_timestamp_secondes 300", t5), ("empire_gitops_synchro_timestamp_secondes 300", t6),
                 ("empire_gitops_synchro_timestamp_secondes 300", t7)):
        if x + "\n" not in t:
            ko.append("synchro " + x)
    if strategie({}) != "linear" or "{strategie=\"linear\"} 400" not in cout_par_strategie({}, "linear", 1.0, 400):
        ko.append("stratégie")
    uu = unites_user_metriques(
        [{"unit": "restic-sauvegarde.timer", "active": "active"},
         {"unit": "restic-sauvegarde.service", "active": "inactive"},
         {"unit": "empire-gitops-tour.timer", "active": "active"}],
        {"restic-sauvegarde.timer": 1798854720, "empire-gitops-tour.timer": 1798854000})
    for x in ('node_user_systemd_unit_state{name="restic-sauvegarde.timer",state="active",scope="user"} 1',
              'node_user_systemd_unit_state{name="empire-gitops-tour.timer",state="active",scope="user"} 1',
              'node_user_systemd_timer_last_trigger_seconds{name="restic-sauvegarde.timer",scope="user"} 1798854720',
              "# TYPE node_user_systemd_unit_state gauge",
              "# TYPE node_user_systemd_timer_last_trigger_seconds gauge"):
        if x not in uu:
            ko.append("unites user " + x)
    # systemctl --user injoignable : aucune serie, jamais d'exception
    vide = unites_user_lire(lambda args: (_ for _ in ()).throw(OSError()))
    if vide != ([], {}):
        ko.append("unites user sans session")
    faux = {"list-units --all --type=service,timer --output=json":
            '[{"unit":"a.timer","active":"active"},{"unit":"b.service","active":"failed"}]'}
    def _faux(args, _f=faux):
        cle = " ".join(args)
        if cle in _f:
            return _f[cle]
        if args[0] == "show" and args[1] == "a.timer":
            return "@1798850000\n"
        return ""
    us, tg = unites_user_lire(_faux)
    if len(us) != 2 or tg.get("a.timer") != 1798850000 or "b.service" in tg:
        ko.append("unites user lecture %s %s" % (us, tg))
    print("DELAIS_OK" if not ko else "DELAIS_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    sys.exit(principal(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "?", sys.argv[3] if len(sys.argv) > 3 else None))
