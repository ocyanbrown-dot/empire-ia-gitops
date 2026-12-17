#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Budgets par appelant dans agentgateway (passerelle 5798).

Remplace la coupure maison de garde_ghost.py comme barrière principale (FOCUS points 2 et 5) : le module officiel
agentgateway v1.8.1 (politique llm.policies.apiKey, budgets en jetons, base sqlite) refuse lui-même en 429
« budget_exceeded » un appel de bascule_quota au-delà de sa part de la semaine Ghost. Ce script ne fait que DÉCLARER
cette politique dans la config d'agentgateway et la PROUVER ; il ne compte rien lui-même.

Le nom d'appelant (en-tête X-Porte-Appelant, déjà posé par chaque programme pour la porte 5799) sert de clé : mode
« permissive », donc tout appelant sans budget (tos_production, juges, sonde...) passe comme avant.

Usage :
  budget_passerelle.py construire --reglages R --config C --sortie S
        lit la config agentgateway C, y pose la politique, écrit S (C n'est pas touché) ; code 2 si conflit
  budget_passerelle.py preuve --reglages R --binaire B [--sortie F]
        lance le vrai binaire agentgateway B devant un faux Ghost local et sort 0 seulement si :
        bascule_quota est refusé (429 budget_exceeded) au-delà de son budget du jour ET, seul, au-delà de 60 % de la
        semaine ; tos_production et les autres appelants passent ; le canari est refusé sans aucun appel au modèle ;
        le refus tient après un redémarrage (budgets gardés en base).
R : JSON, ou le defaults/main.yml du rôle (clés bascule_glm_*)."""
import copy, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

try:
    import yaml
except ImportError:  # PyYAML est sur le VPS (lots 4 et 5) et dans la CI ; sans lui, rien n'est touché
    yaml = None

ENTETE = "X-Porte-Appelant"
MODELE = "glm-5-3-flash-uncensored"


def reglages(chemin):
    txt = open(chemin).read()
    d = json.loads(txt) if chemin.endswith(".json") else yaml.safe_load(txt)
    p = "bascule_glm_"
    g = lambda k: d[k] if k in d else d[p + k]
    r = {k: g(k) for k in ("quota_hebdo_jetons", "part_bascule_pct", "marge_appel_jetons", "budget_semaine_jetons",
                           "plafond_jour_jetons", "appelant_bascule", "appelant_canari")}
    for k in ("quota_hebdo_jetons", "part_bascule_pct", "marge_appel_jetons", "budget_semaine_jetons", "plafond_jour_jetons"):
        r[k] = int(r[k])
    return r


def verifier_arith(r):
    """Les chiffres tiennent les règles d'Ocyan (17/12) : part de la semaine, plafond du jour <= 1/7 du quota."""
    part = r["quota_hebdo_jetons"] * r["part_bascule_pct"] // 100
    m = r["marge_appel_jetons"]
    return [
        ("plafond du jour %d <= 1/7 du quota hebdo (%d)" % (r["plafond_jour_jetons"], r["quota_hebdo_jetons"] // 7),
         r["plafond_jour_jetons"] <= r["quota_hebdo_jetons"] // 7),
        # une semaine Ghost (lun 06:00 ET) touche au plus 8 jours UTC : 8 plafonds + 8 dépassements d'un appel <= la part
        ("8 jours UTC au plafond (+ 1 appel chacun) = %d <= %d %% du quota (%d)" % (8 * (r["plafond_jour_jetons"] + m), r["part_bascule_pct"], part),
         8 * (r["plafond_jour_jetons"] + m) <= part),
        ("budget 7 jours %d + 1 appel <= %d" % (r["budget_semaine_jetons"], part), r["budget_semaine_jetons"] + m <= part),
    ]


def politique(r, seulement=None):
    def budget(nom, montant, fenetre):
        return {"name": nom, "limit": {"unit": "Tokens", "amount": montant}, "window": {"rolling": fenetre},
                "onBudgetExceeded": "Block"}
    b = [budget("jour", r["plafond_jour_jetons"], "24h"), budget("semaine", r["budget_semaine_jetons"], "7d")]
    if seulement:
        b = [x for x in b if x["name"] == seulement]
    return {"mode": "permissive", "location": {"header": {"name": ENTETE}},
            "keys": [{"key": r["appelant_bascule"], "metadata": {"name": r["appelant_bascule"]}, "budgets": b},
                     # canari : budget 0, refusé avant tout appel au modèle (0 jeton Ghost), sondé par Gatus
                     {"key": r["appelant_canari"], "metadata": {"name": r["appelant_canari"]},
                      "budgets": [budget("jour", 0, "24h")]}]}


def construire(cfg, r, seulement=None, base_defaut=None):
    """Pose la politique dans une config agentgateway (dict). Rend (config, remarques) ; lève ValueError si conflit."""
    cfg = copy.deepcopy(cfg)
    rem = []
    llm = cfg.get("llm")
    if not isinstance(llm, dict) or not llm.get("models"):
        raise ValueError("config sans llm.models : ce n'est pas la passerelle GLM attendue (lot 4)")
    pol = llm.setdefault("policies", {}) or {}
    llm["policies"] = pol
    neuve = politique(r, seulement)
    avant = pol.get("apiKey")
    if avant:
        if avant.get("location") != neuve["location"]:
            raise ValueError("une politique apiKey existe déjà avec une autre source de clé (%s) : à trancher, rien n'est touché" % avant.get("location"))
        nos = {k["key"] for k in neuve["keys"]}
        autres = [k for k in avant.get("keys") or [] if k.get("key") not in nos]
        neuve["keys"] = autres + neuve["keys"]
        if autres:
            rem.append("%d clé(s) existante(s) gardée(s)" % len(autres))
        if avant.get("mode") != neuve["mode"]:
            rem.append("mode %s -> permissive" % avant.get("mode"))
    pol["apiKey"] = neuve
    c = cfg.setdefault("config", {})
    if not (c.get("database") or {}).get("url"):
        if not base_defaut:
            raise ValueError("config.database.url absent : les budgets ne survivraient pas à un redémarrage")
        c["database"] = dict(c.get("database") or {}, url=base_defaut)
        rem.append("base des budgets ajoutée : " + base_defaut)
    return cfg, rem


# ---------------------------------------------------------------- preuve
def port_libre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class FauxGhost:
    """Faux fournisseur OpenAI local : répond 200 et annonce `jetons` jetons consommés par appel."""

    def __init__(self, jetons):
        import http.server
        self.jetons, self.appels = jetons, 0
        moi = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("content-length") or 0)
                self.rfile.read(n)
                moi.appels += 1
                e = moi.jetons * 9 // 10
                r = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": MODELE,
                                "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
                                "usage": {"prompt_tokens": e, "completion_tokens": moi.jetons - e, "total_tokens": moi.jetons}}).encode()
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(r)))
                self.end_headers()
                self.wfile.write(r)

            def log_message(self, *a):
                pass

        self.port = port_libre()
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", self.port), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def arreter(self):
        self.srv.shutdown()


def appel(port, appelant):
    corps = json.dumps({"model": MODELE, "messages": [{"role": "user", "content": "ok"}]}).encode()
    h = {"content-type": "application/json"}
    if appelant:
        h[ENTETE] = appelant
    rq = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % port, data=corps, headers=h, method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=15) as x:
            return x.status, x.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as x:
        return x.code, x.read().decode("utf-8", "replace")
    except Exception as x:
        return None, "%s %s" % (type(x).__name__, x)


class Passerelle:
    def __init__(self, binaire, dossier, cfg):
        self.binaire, self.dossier, self.proc = binaire, dossier, None
        self.chemin = os.path.join(dossier, "config.yaml")
        self.port = cfg["gateways"]["default"]["port"]
        self.pret = cfg["config"]["readinessAddr"]
        self.admin = cfg["config"]["adminAddr"]
        yaml.safe_dump(cfg, open(self.chemin, "w"), sort_keys=False)

    def demarrer(self):
        self.journal = open(os.path.join(self.dossier, "agentgateway.log"), "a")
        self.proc = subprocess.Popen([self.binaire, "-f", self.chemin], stdout=self.journal, stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                urllib.request.urlopen("http://%s/healthz/ready" % self.pret, timeout=1).close()
                return True
            except Exception:
                if self.proc.poll() is not None:
                    return False
                time.sleep(0.2)
        return False

    def arreter(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.journal.close()

    def etat_budgets(self, cle):
        try:
            with urllib.request.urlopen("http://%s/api/budgets/status?apiKeyName=%s" % (self.admin, cle), timeout=5) as x:
                return json.loads(x.read())
        except Exception as x:
            return {"erreur": str(x)}


def config_essai(dossier, ghost_port):
    return {"config": {"adminAddr": "127.0.0.1:%d" % port_libre(), "readinessAddr": "127.0.0.1:%d" % port_libre(),
                       "statsAddr": "127.0.0.1:%d" % port_libre(), "enableIpv6": False,
                       "database": {"url": "sqlite://" + os.path.join(dossier, "budgets.db")}},
            "gateways": {"default": {"port": port_libre(), "bindAddress": "127.0.0.1"}},
            "llm": {"models": [{"name": MODELE, "provider": "openAI",
                                "params": {"baseUrl": "http://127.0.0.1:%d/v1" % ghost_port, "apiKey": "faux-ghost"}}]}}


def scenario(binaire, r, seulement, lignes):
    """Rend True si le scénario tient. seulement=None : budgets du rôle tels quels ; « semaine » : budget 7 j seul."""
    ok = True
    d = tempfile.mkdtemp(prefix="preuve-budget-")
    cible = r["plafond_jour_jetons"] if seulement is None else r["budget_semaine_jetons"]
    ghost = FauxGhost(cible // 2 + 1)  # 2 appels passent, le 2e franchit le budget, le 3e doit être refusé
    nom = "budget du jour (%d jetons) et de la semaine" % r["plafond_jour_jetons"] if seulement is None else \
        "budget de la semaine seul (%d jetons = %d %% de %d moins la marge)" % (r["budget_semaine_jetons"], r["part_bascule_pct"], r["quota_hebdo_jetons"])
    lignes.append("== scénario : %s ; faux Ghost à %d jetons par appel ==" % (nom, ghost.jetons))

    def note(bon, texte):
        nonlocal ok
        ok = ok and bon
        lignes.append("%s %s" % ("OK  " if bon else "FAUX", texte))

    try:
        cfg, rem = construire(config_essai(d, ghost.port), r, seulement)
        pg = Passerelle(binaire, d, cfg)
        if not pg.demarrer():
            note(False, "agentgateway ne démarre pas : " + open(os.path.join(d, "agentgateway.log")).read()[-400:])
            return False
        a = r["appelant_bascule"]
        codes = [appel(pg.port, a) for _ in range(3)]
        note([c for c, _ in codes[:2]] == [200, 200], "%s : 2 premiers appels passent (%s)" % (a, [c for c, _ in codes[:2]]))
        c3, b3 = codes[2]
        note(c3 == 429 and "budget_exceeded" in b3, "%s au-delà du budget : %s %s" % (a, c3, b3[:90]))
        for x in ("tos_production", "intention-ocyan", None):
            c, b = appel(pg.port, x)
            note(c == 200, "%s passe pendant que %s est bloqué : %s" % (x or "(sans nom d'appelant)", a, c))
        avant = ghost.appels
        c, b = appel(pg.port, r["appelant_canari"])
        note(c == 429 and "budget_exceeded" in b and ghost.appels == avant,
             "canari %s : %s, appels au modèle pendant le canari : %d (attendu 429 et 0)" % (r["appelant_canari"], c, ghost.appels - avant))
        st = pg.etat_budgets(a)
        sem = [x for x in st.get("budgets", []) if x.get("name") == "semaine"]
        if sem:
            note(int(sem[0]["limit"]["amount"]) == r["budget_semaine_jetons"] and sem[0]["window"]["durationMs"] == 7 * 86400000,
                 "état lu par Gatus (/api/budgets/status) : semaine %s / %s jetons" % (sem[0]["usage"]["used"], sem[0]["limit"]["amount"]))
        else:
            note(False, "état des budgets illisible : %s" % str(st)[:200])
        pg.arreter()
        if not pg.demarrer():
            note(False, "agentgateway ne redémarre pas")
            return False
        c, b = appel(pg.port, a)
        note(c == 429, "après redémarrage, %s toujours refusé (budgets gardés en base) : %s" % (a, c))
        c, _ = appel(pg.port, "tos_production")
        note(c == 200, "après redémarrage, tos_production passe : %s" % c)
        pg.arreter()
    except Exception as x:
        note(False, "exception %s : %s" % (type(x).__name__, x))
    finally:
        ghost.arreter()
        shutil.rmtree(d, ignore_errors=True)
    return ok


def preuve(binaire, r, sortie):
    lignes = ["Preuve du budget bascule_quota dans agentgateway, %s" % time.strftime("%d/%m %H:%M:%S %Z"),
              "binaire : %s" % subprocess.run([binaire, "-V"], capture_output=True, text=True).stdout.strip()]
    ok = True
    for t, bon in verifier_arith(r):
        ok = ok and bon
        lignes.append("%s %s" % ("OK  " if bon else "FAUX", t))
    ok = scenario(binaire, r, None, lignes) and ok
    ok = scenario(binaire, r, "semaine", lignes) and ok
    lignes.append("VERDICT : %s" % ("agentgateway refuse bascule_quota au-delà de sa part, la production passe" if ok else "ÉCHEC, voir lignes FAUX"))
    t = "\n".join(lignes) + "\n"
    if sortie:
        os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
        open(sortie, "w").write(t)
    print(t, end="")
    return 0 if ok else 1


def main(argv):
    if yaml is None:
        print("PyYAML absent : rien n'est fait")
        return 2
    if len(argv) < 2 or argv[1] not in ("construire", "preuve"):
        print(__doc__)
        return 2
    arg = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
    r = reglages(arg("--reglages"))
    if argv[1] == "preuve":
        return preuve(arg("--binaire"), r, arg("--sortie"))
    faux = [t for t, bon in verifier_arith(r) if not bon]
    if faux:
        print("réglages refusés : " + " ; ".join(faux))
        return 2
    try:
        cfg, rem = construire(yaml.safe_load(open(arg("--config"))), r, base_defaut=arg("--base-defaut"))
    except ValueError as x:
        print("CONFLIT : %s" % x)
        return 2
    fd = os.open(arg("--sortie"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # la config porte des secrets (traces)
    with os.fdopen(fd, "w") as fh:
        yaml.safe_dump(cfg, fh, sort_keys=False, allow_unicode=True)
    print("politique posée%s" % ((" ; " + " ; ".join(rem)) if rem else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
