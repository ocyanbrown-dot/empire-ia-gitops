"""Canari Molecule : le battement Gatus part vraiment depuis l'image python:3.12-slim, sans wget ni curl (issue 935).

La fonction pousse() du job est jouée pour de vrai, avec un PATH qui ne contient que python3, contre un faux Gatus local.
"""
import http.server
import pathlib
import re
import subprocess
import sys
import textwrap
import threading

JOB = pathlib.Path(__file__).resolve().parents[1] / "nomad/jobs/canari-molecule.nomad.hcl"


def jouer(tmp_path, port):
    texte = JOB.read_text(encoding="utf-8")
    fonction = textwrap.dedent(re.search(r"^ *pousse\(\) \{\n.*?^ {8}\}\n", texte, re.M | re.S).group(0))
    script = 'cle="modules_molecule-temoin"\n' + fonction.replace("18090", str(port)) + 'pousse "success=true"\n'
    outils = tmp_path / "bin"
    outils.mkdir()
    (outils / "python3").symlink_to(sys.executable)
    return subprocess.run(["/bin/sh", "-c", script], env={"PATH": str(outils), "GATUS_TOKEN": "essai"},
                          capture_output=True, text=True, timeout=60, check=False)


def test_battement_recu_sans_wget(tmp_path):
    recus = []

    class Gatus(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            recus.append((self.path, self.headers["Authorization"]))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    serveur = http.server.HTTPServer(("127.0.0.1", 0), Gatus)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    try:
        sortie = jouer(tmp_path, serveur.server_port)
    finally:
        serveur.shutdown()
        serveur.server_close()
    assert sortie.returncode == 0, sortie.stderr
    assert recus == [("/api/v1/endpoints/modules_molecule-temoin/external?success=true", "Bearer essai")]


def test_battement_non_envoye_fait_echouer(tmp_path):
    # Port 1 : personne n'écoute.
    assert jouer(tmp_path, 1).returncode != 0
