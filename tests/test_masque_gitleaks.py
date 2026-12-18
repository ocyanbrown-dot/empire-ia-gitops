"""Masque du connecteur « Cloudfare MPC » (mcp-duet) remplacé par gitleaks, en ne lisant que les fichiers modifiés.

Cause racine des pointes du VPS à :02 et :32 (18/12, etat/masque.json : 180,8 s de 14:30:43 à 14:33:44) : la pièce
maison generer_masque.py relit en entier, toutes les 30 min, le contenu de chaque fichier de ~/.hermes, ~/empire-ia
et ~/duet. Décision du 18/12 19:49Z : gitleaks (gitleaks/gitleaks, gardé par Ocyan le 16/12), géré par GitOps, qui
ne lit que les fichiers modifiés depuis le passage précédent, avec un passage complet par jour.

Rouge sur main : le script n'existe pas. Vert : 2e passage sans changement = 0 fichier lu, un fichier modifié ou
déplacé dans l'arbre est relu, un secret retiré sort du masque, une erreur de gitleaks ne rétrécit jamais le masque.
Ici gitleaks est remplacé par un double (même ligne de commande, même rapport JSON) ; la preuve réelle est sur le VPS."""
import json
import os
import re
import subprocess
import sys
import textwrap
import time

from conftest import RACINE

SCRIPT = os.path.join(RACINE, "roles/masque_connecteur/files/masque_gitleaks.py")

DOUBLE = textwrap.dedent(r'''
    #!/usr/bin/env python3
    # Double de gitleaks : « gitleaks dir <chemin> ... --report-path <f> », rapport JSON [{"File": ...}].
    import json, os, re, sys
    a = sys.argv[1:]
    if os.environ.get("DOUBLE_ECHEC"):
        sys.exit(2)
    cible, rapport = a[1], a[a.index("--report-path") + 1]
    lus = os.environ.get("DOUBLE_LUS")
    motif = re.compile(rb"sk-ant-[A-Za-z0-9_-]{10,}")
    trouves = []
    fichiers = [cible] if os.path.isfile(cible) else [os.path.join(d, f) for d, _, fs in os.walk(cible) for f in fs]
    for f in fichiers:
        if lus:
            open(lus, "a").write(os.path.realpath(f) + "\n")
        if motif.search(open(f, "rb").read()):
            trouves.append({"File": f, "RuleID": "anthropic-api-key", "Secret": "REDACTED"})
    json.dump(trouves, open(rapport, "w"))
''').lstrip()

SECRET = "ANTHROPIC=sk-ant-" + "a" * 20 + "\n"


def preparer(tmp_path):
    home = tmp_path / "home"
    for d in (".hermes", "empire-ia/etat", "duet"):
        (home / d).mkdir(parents=True)
    (home / "empire-ia/note.txt").write_text("rien\n")
    (home / "empire-ia/cle.txt").write_text(SECRET)
    (home / ".hermes/.env").write_text("X=1\n")
    gl = tmp_path / "gitleaks"
    gl.write_text(DOUBLE)
    gl.chmod(0o755)
    return home, gl


def passer(home, gl, tmp_path, *extra, env=None):
    lus = tmp_path / "lus.txt"
    if lus.exists():
        lus.unlink()
    sortie = home / "empire-ia/masque_connecteur/masque.json"
    e = dict(os.environ, HOME=str(home), DOUBLE_LUS=str(lus), **(env or {}))
    r = subprocess.run([sys.executable, SCRIPT, "--gitleaks", str(gl), "--sortie", str(sortie)] + list(extra),
                       capture_output=True, text=True, env=e, timeout=60)
    m = json.loads(sortie.read_text()) if sortie.exists() else None
    n = len(lus.read_text().splitlines()) if lus.exists() else 0
    return r, m, n


def test_deuxieme_passage_sans_changement_ne_lit_rien(tmp_path):
    home, gl = preparer(tmp_path)
    r, m, n = passer(home, gl, tmp_path)
    assert r.returncode in (0, 10), r.stderr
    assert m["mode"] == "complet" and n >= 3
    assert str(home / "empire-ia/cle.txt") in m["chemins"]
    assert str(home / ".hermes/.env") in m["chemins"]
    assert str(home / "empire-ia/note.txt") not in m["chemins"]
    r, m2, n = passer(home, gl, tmp_path)
    assert r.returncode == 0, r.stderr
    assert m2["mode"] == "modifies" and m2["lus"] == 0 and n == 0
    assert m2["sceau"] == m["sceau"]


def test_fichier_modifie_ou_deplace_est_relu(tmp_path):
    home, gl = preparer(tmp_path)
    passer(home, gl, tmp_path)
    time.sleep(0.05)
    (home / "duet/nouveau.txt").write_text(SECRET)
    vieux = tmp_path / "vieux.txt"
    vieux.write_text(SECRET)
    os.utime(vieux, (1_000_000, 1_000_000))  # mtime ancien : seul le ctime du déplacement le trahit
    os.replace(vieux, home / ".hermes/vieux.txt")
    r, m, n = passer(home, gl, tmp_path)
    assert r.returncode == 10, r.stderr
    assert m["lus"] == 2 and n == 2
    assert str(home / "duet/nouveau.txt") in m["chemins"]
    assert str(home / ".hermes/vieux.txt") in m["chemins"]
    time.sleep(0.05)
    (home / "duet/nouveau.txt").write_text("plus rien\n")
    r, m, n = passer(home, gl, tmp_path)
    assert str(home / "duet/nouveau.txt") not in m["chemins"]
    assert str(home / ".hermes/vieux.txt") in m["chemins"] and n == 1


def test_fichier_supprime_sort_du_masque(tmp_path):
    home, gl = preparer(tmp_path)
    passer(home, gl, tmp_path)
    (home / "empire-ia/cle.txt").unlink()
    r, m, n = passer(home, gl, tmp_path)
    assert str(home / "empire-ia/cle.txt") not in m["chemins"]


def test_erreur_de_gitleaks_garde_le_masque(tmp_path):
    home, gl = preparer(tmp_path)
    _, m, _ = passer(home, gl, tmp_path)
    time.sleep(0.05)
    (home / "duet/autre.txt").write_text("x\n")
    r, m2, _ = passer(home, gl, tmp_path, env={"DOUBLE_ECHEC": "1"})
    assert r.returncode == 1
    assert m2 == m
    r, m3, n = passer(home, gl, tmp_path)
    assert n == 1, "le fichier non lu à cause de l'erreur est relu au passage suivant"


def test_passage_complet_une_fois_par_jour(tmp_path):
    home, gl = preparer(tmp_path)
    passer(home, gl, tmp_path)
    etat = home / "empire-ia/masque_connecteur/etat.json"
    e = json.loads(etat.read_text())
    e["complet"] -= 86401
    etat.write_text(json.dumps(e))
    _, m, n = passer(home, gl, tmp_path)
    assert m["mode"] == "complet" and n >= 3


def test_dossiers_elagues_jamais_lus(tmp_path):
    home, gl = preparer(tmp_path)
    (home / "empire-ia/node_modules").mkdir()
    (home / "empire-ia/node_modules/x.js").write_text(SECRET)
    (home / "empire-ia/masque_connecteur").mkdir()
    _, m, _ = passer(home, gl, tmp_path)
    lus = (tmp_path / "lus.txt").read_text()
    assert "node_modules" not in lus and "masque_connecteur" not in lus


def test_config_gitleaks_garde_le_motif_de_l_ancien_masque():
    conf = open(os.path.join(RACINE, "roles/masque_connecteur/files/gitleaks_masque.toml"), encoding="utf-8").read()
    assert re.search(r"(?m)^useDefault\s*=\s*true", conf)
    for morceau in ("sk-ant-", "BEGIN [A-Z ]*PRIVATE KEY", "AKIA[0-9A-Z]{16}", "ghp_", "xox[abp]-"):
        assert morceau in conf, morceau


def test_comparaison_avec_l_ancien_masque(tmp_path):
    home, gl = preparer(tmp_path)
    vieux = tmp_path / "ancien.json"
    vieux.write_text(json.dumps({"genere": "x", "nb": 2,
                                 "chemins": [str(home / "empire-ia/cle.txt"), str(home / "empire-ia/oubli.db")]}))
    rap = tmp_path / "rapport.txt"
    passer(home, gl, tmp_path, "--comparer", str(vieux), "--rapport", str(rap))
    t = rap.read_text()
    assert "cachés par l'ancien et pas par gitleaks : 1" in t and "oubli.db" in t


def test_rapport_dit_en_cours_puis_echec(tmp_path):
    """18/12 15:56 ET : la 1re passe de 15:45 n'avait rien écrit, en cours ou échouée, invisible par le connecteur
    (l'échec n'allait qu'au journal systemd). Le rapport dit « en cours » dès le début, puis l'échec avec sa cause."""
    home, gl = preparer(tmp_path)
    rap = tmp_path / "rapport.txt"
    r, _, _ = passer(home, gl, tmp_path, "--rapport", str(rap), env={"DOUBLE_ECHEC": "1"})
    assert r.returncode == 1
    t = rap.read_text()
    assert "ÉCHEC" in t and "code 2" in t, t
    # Le début du passage est écrit avant le travail : un passage tué en route laisse « en cours ».
    src = open(SCRIPT, encoding="utf-8").read()
    assert src.index("en cours") < src.index("for lot in lots("), "« en cours » écrit avant gitleaks"


def test_passage_complet_par_tranches(tmp_path):
    """18/12 16:18 ET : la 1re passe complète, d'un seul tenant à 25 % d'un cœur, n'a pas fini en 30 min et a poussé
    le VPS au-dessus de son plafond de 30 % (etat/eau.txt : 31,7 à 36,9 % de 16:08 à 16:18). Le passage complet est
    découpé : chaque passage lit les fichiers modifiés puis des lots du passage complet jusqu'à son budget de temps,
    et le reste attend le passage suivant. Gitleaks lit chaque lot d'un coup (liens dans un dossier temporaire)."""
    home, gl = preparer(tmp_path)
    for i in range(5):
        (home / f"duet/f{i}.txt").write_text("rien\n")
    (home / "duet/zz_cle.txt").write_text(SECRET)
    rap = tmp_path / "rapport.txt"
    total, tours, m = 0, 0, None
    while tours < 20:
        tours += 1
        r, m, n = passer(home, gl, tmp_path, "--budget", "0", "--lot-fichiers", "2", "--rapport", str(rap))
        assert r.returncode in (0, 10), r.stderr
        assert n <= 2, "un seul lot par passage avec un budget nul"
        total += n
        if m["mode"] == "modifies":
            break
        assert "restants" in rap.read_text()
    assert tours > 3, "le passage complet a bien été découpé"
    assert m["lus"] == 0 and total == 9, "chaque fichier lu une fois : 3 de départ + 6"
    assert str(home / "duet/zz_cle.txt") in m["chemins"] and str(home / "empire-ia/cle.txt") in m["chemins"]


def test_unite_bridee_sous_le_plafond_du_vps():
    """Plafond du VPS (Ocyan 18/12 19:23Z) : moins de 30 % de tout son processeur. Le masque prend au plus 10 % d'un
    cœur (5 % du VPS à 2 cœurs) et s'arrête à son budget de temps."""
    d = open(os.path.join(RACINE, "roles/masque_connecteur/defaults/main.yml"), encoding="utf-8").read()
    q = int(re.search(r'masque_connecteur_cpu_quota: "(\d+)%"', d).group(1))
    assert q <= 10
    svc = open(os.path.join(RACINE, "roles/masque_connecteur/templates/masque-gitleaks.service.j2"), encoding="utf-8").read()
    assert "--budget" in svc
