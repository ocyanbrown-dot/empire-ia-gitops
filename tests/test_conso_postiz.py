"""Preuve rouge-vert [F-16] du consommateur ARGENT #175 Postiz.

Le code des deux jobs (service conso-postiz et canari canari-conso-postiz) vit en ligne dans les heredocs HCL. Ce test
les extrait, joue le --selftest du service (logique du gate honnête : sans clés, publication_ok ABSENT ; avec clés et
Postiz 200, publication_ok=1 et la clé n'apparaît jamais en clair ; Postiz 401, publication_ok=0) et compile le canari.

Sur main (les jobs n'existent pas encore) ce test échoue (fichiers absents) ; sur la branche il passe.
"""
import os
import py_compile
import subprocess
import sys
import tempfile
import textwrap

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICE = os.path.join(RACINE, "nomad/jobs/conso-postiz.nomad.hcl")
CANARI = os.path.join(RACINE, "nomad/jobs/canari-conso-postiz.nomad.hcl")


def _entre(texte, debut, fin):
    i = texte.index(debut) + len(debut)
    return texte[i:texte.index(fin, i)]


def _lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def test_service_selftest_passe():
    """Le service conso-postiz : selftest hors-ligne (aucun réseau, aucun fichier JWT lu)."""
    code = _entre(_lire(SERVICE), "<<CONSOPY\n", "\nCONSOPY")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code)
        chemin = f.name
    try:
        r = subprocess.run([sys.executable, "-I", chemin, "--selftest"],
                           capture_output=True, text=True, timeout=60)
    finally:
        os.unlink(chemin)
    assert r.returncode == 0, "selftest en échec :\n%s\n%s" % (r.stdout, r.stderr)
    assert "SELFTEST OK" in r.stdout, r.stdout


def test_canari_python_compile():
    """Le canari conso-postiz : le script inline compile (syntaxe valide)."""
    hcl = _lire(CANARI)
    # le 2e heredoc <<-EOT, celui du script python (après sa destination)
    apres = hcl[hcl.index("local/canari_conso_postiz.py"):]
    corps = _entre(apres, "<<-EOT\n", "\n        EOT")
    code = textwrap.dedent(corps)
    assert "empire_conso_postiz_publication_ok" in code
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code)
        chemin = f.name
    try:
        py_compile.compile(chemin, doraise=True)
    finally:
        os.unlink(chemin)


def test_canari_gate_honnete():
    """Garde honnête : dans le canari, la ligne empire_conso_postiz_publication_ok n'est écrite que SOUS le garde
    `if etat.get("cles_presentes"):` — sinon la série serait présente sans clés et la preuve de travail ne serait plus
    ILLISIBLE mais fausse-verte/rouge."""
    hcl = _lire(CANARI)
    apres = hcl[hcl.index("local/canari_conso_postiz.py"):]
    code = textwrap.dedent(_entre(apres, "<<-EOT\n", "\n        EOT"))
    i_garde = code.index('if etat.get("cles_presentes"):')
    i_pub = code.index('empire_conso_postiz_publication_ok %d')
    assert i_garde < i_pub, "publication_ok doit être écrit après (sous) le garde cles_presentes"
