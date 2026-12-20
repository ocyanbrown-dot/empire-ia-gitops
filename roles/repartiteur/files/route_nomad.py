#!/usr/bin/env python3
"""Route dorée des sessions Claude Code : chaque commande Bash part en `nomad job dispatch`.

Ocyan 20/12 1:22 AM ET : « pas juste lourde. tout » ; 1:30 AM : « the golden road », rien ne bloque.

Deux modes, un seul fichier (copié en ~/.local/bin/route-nomad par le rôle repartiteur) :

- `route-nomad hook` : hook PreToolUse officiel de Claude Code (matcher Bash). Il lit l'appel sur stdin et rend
  hookSpecificOutput.updatedInput : la même entrée, dont la commande est réécrite pour passer par `route-nomad lance`.
  La commande d'origine reste lisible (heredoc) : les règles de permission de la session la jugent comme avant.
  Aucune décision de permission n'est prise ici : le hook réécrit, il ne refuse ni n'autorise rien.
- `route-nomad lance` : lit la commande sur stdin, la confie au job paramétré session-commande (API HTTP de Nomad),
  suit ses journaux, rend son code de sortie et son dossier final. Si Nomad ne répond pas, la commande tourne sur
  place (route de secours, jamais un mur) et le capteur « processus hors Nomad » la compte.
"""
import base64
import gzip
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

JOB = os.environ.get("ROUTE_NOMAD_JOB", "session-commande-" + socket.gethostname())
# Job « origine seule » (même tâche, contrainte attr.unique.hostname) : Ocyan 20/12 2:45 AM ET, pas d'accès au VPS depuis
# les portables, et seul ~/travail est partagé (~/.ssh ne sort plus de la tour).
JOB_ORIGINE = os.environ.get("ROUTE_NOMAD_JOB_ORIGINE", JOB + "-origine")
TRAVAIL = os.environ.get("ROUTE_NOMAD_TRAVAIL", os.path.expanduser("~/travail"))
# Commandes qui parlent au VPS : ssh/scp/rsync/sftp/sshfs vers vps (alias ou adresses du VPS), gh, et git qui parle à un
# dépôt distant (push, pull, fetch, clone, ls-remote). Mieux vaut garder sur la tour une commande de trop que d'en
# envoyer une sur un portable qui ne peut pas joindre le VPS.
VPS = re.compile(
    r"(\b(ssh|scp|sftp|rsync|sshfs|mosh)\b[^\n]*(\bvps\b|10\.77\.0\.1\b|100\.64\.0\.1\b|srv1928513))"
    r"|(\bvps:)"
    r"|((^|[\s;&|(`$])gh\s)"
    r"|(\bgit\b[^\n;&|]*\s(push|pull|fetch|clone|ls-remote|remote\s+update)\b)"
    r"|(GIT_SSH|ssh-agent|ssh-add|~/\.ssh|/home/godadmin/\.ssh)")
TACHE = "commande"
# Adresses essayées dans l'ordre : variable, agent local, serveur de la tour (maillage).
ADRESSES = [a for a in (os.environ.get("ROUTE_NOMAD_ADDR"), os.environ.get("NOMAD_ADDR"),
                        "http://127.0.0.1:4646", "http://100.64.0.2:4646") if a]
# Nomad refuse une charge (payload) de plus de 16 KiB : elle part compressée ; au-delà, route de secours.
CHARGE_MAX = 16 * 1024
# Variables jamais copiées dans le job (la charge est gardée dans l'état de Nomad).
MOTS_SECRETS = ("TOKEN", "KEY", "SECRET", "PASSWORD", "PASSWD", "AUTH", "CREDENTIAL", "COOKIE")
VARIABLES_LOCALES = {"ROUTE_NOMAD_FICHIER", "PWD", "OLDPWD", "SHLVL", "_", "PS1", "PROMPT_COMMAND", "BASH_ENV", "ENV"}
ETAT = os.path.expanduser(os.environ.get("ROUTE_NOMAD_ETAT", "~/.local/state/route-nomad"))
FIN_DOSSIER = "\x1eroute-nomad-dossier:"
PREFIXE = "route-nomad lance"


def binaire():
    return os.environ.get("ROUTE_NOMAD_BIN", os.path.expanduser("~/.local/bin/route-nomad"))


# ---------------------------------------------------------------- hook PreToolUse
def deja_routee(commande):
    return PREFIXE in commande.split("\n", 1)[0] or commande.lstrip().startswith(binaire() + " lance")


def reecrire(commande):
    """La commande d'origine, intacte dans un heredoc à délimiteur aléatoire, puis le retour au dossier final."""
    fin = "ROUTE_NOMAD_" + secrets.token_hex(6)
    while fin in commande:
        fin = "ROUTE_NOMAD_" + secrets.token_hex(6)
    b = binaire()
    return (f"__rf=$(mktemp -u \"${{TMPDIR:-/tmp}}/route-nomad.XXXXXXXX\"); ROUTE_NOMAD_FICHIER=$__rf {b} lance <<'{fin}'\n"
            f"{commande}\n{fin}\n"
            f"__rn=$?; __rd=$(cat \"$__rf\" 2>/dev/null) && cd \"$__rd\" 2>/dev/null; rm -f \"$__rf\"; (exit $__rn)")


def hook(entree):
    """Rend la sortie JSON du hook, ou None quand l'appel n'est pas à réécrire."""
    if entree.get("tool_name") != "Bash":
        return None
    entree_outil = dict(entree.get("tool_input") or {})
    commande = entree_outil.get("command") or ""
    if not commande.strip() or deja_routee(commande) or os.environ.get("ROUTE_NOMAD") == "non":
        return None
    entree_outil["command"] = reecrire(commande)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": entree_outil}}


# ---------------------------------------------------------------- lanceur
def environnement(env=None):
    env = os.environ if env is None else env
    garde = {}
    for nom, val in env.items():
        if nom in VARIABLES_LOCALES or nom.startswith(("NOMAD_", "BASH_FUNC_")):
            continue
        if any(m in nom.upper() for m in MOTS_SECRETS):
            continue
        garde[nom] = val
    return garde


def script(commande, dossier, env):
    """Le script bash lancé par la tâche : environnement, dossier, commande, puis le dossier final sur stderr."""
    q = lambda s: "'" + s.replace("'", "'\\''") + "'"
    lignes = ["#!/bin/bash"]
    lignes += [f"export {n}={q(v)}" for n, v in sorted(env.items()) if n.replace("_", "").isalnum()]
    lignes += [f"cd {q(dossier)} || exit 1",
               # trap EXIT : le dossier final revient même si la commande fait « exit » (canari du 20/12)
               f"trap 'printf \"{FIN_DOSSIER}%s\\n\" \"$PWD\" >&2' EXIT",
               # Un seul écrivain par dépôt git (verrous de git sur NFS, Ocyan 20/12 2:33 AM ET) : verrou flock (NFSv4) par
               # dépôt, attendu au plus 10 min, puis la commande part quand même (jamais un mur).
               # Verrous dans ~/travail/.verrous : le seul dossier vu par toutes les machines (Ocyan 20/12 2:45 AM ET).
               'if __t=$(git rev-parse --show-toplevel 2>/dev/null); then mkdir -p "$HOME/travail/.verrous" '
               '&& exec 9>"$HOME/travail/.verrous/$(printf %s "$(realpath "$__t")" | md5sum | cut -c1-16).lock" '
               '&& { flock -w 600 9 || echo "route-nomad : verrou du dépôt $__t non obtenu en 10 min" >&2; }; fi',
               f"eval {q(commande)}"]
    return "\n".join(lignes) + "\n"


def charge(texte):
    return gzip.compress(texte.encode("utf-8"), 6)


class Nomad:
    def __init__(self, adresses=None, delai=5):
        self.adresses = adresses or ADRESSES
        self.adresse = None
        self.delai = delai

    def appel(self, methode, chemin, corps=None, delai=None, brut=False):
        essais = [self.adresse] if self.adresse else self.adresses
        derniere = None
        for a in essais:
            req = urllib.request.Request(a + chemin, method=methode,
                                         data=None if corps is None else json.dumps(corps).encode())
            if os.environ.get("NOMAD_TOKEN"):
                req.add_header("X-Nomad-Token", os.environ["NOMAD_TOKEN"])
            try:
                rep = urllib.request.urlopen(req, timeout=delai or self.delai)
                self.adresse = a
                return rep if brut else json.loads(rep.read() or b"null")
            except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
                derniere = e
                if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                    raise
        raise derniere


def compter(nom):
    """Compteurs lus par le capteur (route_nomad_commandes_total{route=...})."""
    try:
        os.makedirs(ETAT, exist_ok=True)
        chemin = os.path.join(ETAT, nom)
        try:
            n = int(open(chemin).read().strip() or 0)
        except (OSError, ValueError):
            n = 0
        tmp = chemin + f".{os.getpid()}"
        open(tmp, "w").write(str(n + 1))
        os.replace(tmp, chemin)
    except OSError:
        pass


def ecrire_dossier(dossier):
    if os.environ.get("ROUTE_NOMAD_FICHIER"):
        try:
            open(os.environ["ROUTE_NOMAD_FICHIER"], "w").write(dossier)
        except OSError:
            pass


def sur_place(commande, raison):
    compter("secours")
    print(f"route-nomad: Nomad injoignable ({raison}), commande lancée sur place", file=sys.stderr)
    fichier = os.environ.get("ROUTE_NOMAD_FICHIER", "/dev/null")
    fin = subprocess.run(["/bin/bash", "-c", "trap 'printf %s \"$PWD\" > \"$__RN_F\"' EXIT\n" + commande],
                         env=dict(os.environ, __RN_F=fichier))
    return fin.returncode


def suivre(nomad, alloc, type_, sortie, final):
    """Recopie un journal de la tâche (stdout ou stderr) par décalage jusqu'à sa fin ; retient le dossier final.

    Pas de follow=true : ce flux ne se ferme pas à la mort de la tâche (mesuré le 20/12, 20 s perdues par commande)."""
    decalage, reste, derniere = 0, b"", False
    while True:
        derniere = bool(final.get("fini"))
        q = urllib.parse.urlencode({"task": TACHE, "type": type_, "origin": "start", "offset": decalage, "plain": "true"})
        try:
            bloc = nomad.appel("GET", f"/v1/client/fs/logs/{alloc}?{q}", delai=30, brut=True).read()
        except Exception:
            bloc = b""
        if bloc:
            decalage += len(bloc)
            if type_ == "stderr":
                reste += bloc
                *lignes, reste = reste.split(b"\n")
                for ligne in lignes:
                    t = ligne.decode("utf-8", "replace")
                    if t.startswith(FIN_DOSSIER):
                        final["dossier"] = t[len(FIN_DOSSIER):]
                    else:
                        sortie.write(ligne + b"\n")
            else:
                sortie.write(bloc)
            sortie.flush()
            continue
        if derniere:
            break
        time.sleep(0.15)
    if reste and not reste.decode("utf-8", "replace").startswith(FIN_DOSSIER):
        sortie.write(reste)
        sortie.flush()


def etat_alloc(alloc_json):
    st = (alloc_json.get("TaskStates") or {}).get(TACHE) or {}
    code = None
    for ev in st.get("Events") or []:
        if ev.get("Type") == "Terminated":
            code = int((ev.get("Details") or {}).get("exit_code", ev.get("ExitCode", 1)) or 0)
    return alloc_json.get("ClientStatus"), st.get("State"), code


def dans_travail(dossier, travail=None):
    travail = os.path.realpath(travail or TRAVAIL)
    reel = os.path.realpath(dossier)
    return reel == travail or reel.startswith(travail + os.sep)


def job_pour(commande, dossier, travail=None):
    """session-commande-<origine> si la commande peut aller partout, sinon la variante « origine seule »."""
    if VPS.search(commande) or not dans_travail(dossier, travail):
        return JOB_ORIGINE
    return JOB


def lance(commande, nomad=None):
    nomad = nomad or Nomad()
    dossier = os.getcwd()
    job = job_pour(commande, dossier)
    texte = script(commande, dossier, environnement())
    donnees = charge(texte)
    if len(donnees) > CHARGE_MAX:
        return sur_place(commande, f"commande de {len(donnees)} octets compressés, plus de 16 KiB")
    corps = {"Payload": base64.b64encode(donnees).decode(),
             "Meta": {"dossier": dossier,
                      "session": os.environ.get("CLAUDE_CODE_SESSION_ID", os.environ.get("CLAUDE_SESSION_ID", ""))[:64]}}
    try:
        rep = nomad.appel("POST", f"/v1/job/{job}/dispatch", corps)
    except Exception as e:  # Nomad absent, job absent : la commande passe quand même, sur l'origine (jamais ailleurs)
        return sur_place(commande, e)
    enfant, evaluation = rep["DispatchedJobID"], rep.get("EvalID")
    compter("nomad")

    def arreter(signum, _):
        try:
            nomad.appel("DELETE", f"/v1/job/{urllib.parse.quote(enfant, safe='')}")
        finally:
            os._exit(128 + signum)

    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, arreter)

    alloc = None
    debut = time.time()
    while alloc is None:
        allocs = nomad.appel("GET", f"/v1/job/{urllib.parse.quote(enfant, safe='')}/allocations")
        if allocs:
            alloc = allocs[0]["ID"]
            break
        if evaluation and time.time() - debut > 2:
            ev = nomad.appel("GET", f"/v1/evaluation/{evaluation}")
            if ev.get("Status") == "blocked" or ev.get("FailedTGAllocs"):
                print(f"route-nomad: {enfant} en attente de place (aucune machine libre pour l'instant)", file=sys.stderr)
                evaluation = None
        time.sleep(0.1)

    final = {}
    fils = [threading.Thread(target=suivre, args=(nomad, alloc, t, s, final), daemon=True)
            for t, s in (("stdout", sys.stdout.buffer), ("stderr", sys.stderr.buffer))]
    for f in fils:
        f.start()
    code = None
    while code is None:
        statut, etat, code_t = etat_alloc(nomad.appel("GET", f"/v1/allocation/{alloc}"))
        if statut in ("complete", "failed", "lost") and etat == "dead":
            code = code_t if code_t is not None else (0 if statut == "complete" else 1)
        else:
            time.sleep(0.15)
    final["fini"] = True
    for f in fils:
        f.join(timeout=10)
    ecrire_dossier(final.get("dossier", dossier))
    return code


def main(argv):
    mode = argv[1] if len(argv) > 1 else ""
    if mode == "hook":
        try:
            sortie = hook(json.load(sys.stdin))
        except Exception as e:  # un hook cassé ne doit jamais bloquer la session
            print(f"route-nomad hook: {e}", file=sys.stderr)
            return 0
        if sortie:
            json.dump(sortie, sys.stdout)
        return 0
    if mode == "lance":
        return lance(sys.stdin.read())
    print("usage: route-nomad hook|lance", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
