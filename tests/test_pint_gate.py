"""Barrière pint (cloudflare/pint) : sélecteur PromQL mort refusé au CI (auto-guérison à la source).

Preuve rouge→vert ([F-16]) : ces tests échouent sur main (rien de pint n'y existe) et passent sur la tête.
Volontairement en bibliothèque standard seule (le lanceur de la barrière preuve_rouge_vert n'installe que pytest) :
rules_diff.py est appelé en sous-processus, pas importé, pour ne dépendre ni de PyYAML ni de jinja2 dans ce processus.
"""
import os
import re
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lire(rel):
    with open(os.path.join(RACINE, rel), encoding="utf-8") as h:
        return h.read()


def test_pint_dans_outils_binaires():
    """Le binaire pint est figé dans outils_binaires : version, somme liée à sa version, archive tgz, nom interne."""
    t = _lire("roles/outils_utilisateur/defaults/main.yml")
    ver = re.search(r'^pint_version:\s*"([^"]+)"', t, re.M)
    sha = re.search(r'^pint_sha256:\s*"([0-9a-f]{64})"', t, re.M)
    shav = re.search(r'^pint_sha256_version:\s*"([^"]+)"', t, re.M)
    assert ver and sha and shav, "pint_version / pint_sha256 / pint_sha256_version attendus dans outils_utilisateur"
    assert ver.group(1) == shav.group(1), "la somme figée doit être celle de pint_version (relire la somme officielle)"
    assert re.search(r'#\s*renovate:.*depName=cloudflare/pint', t), "annotation Renovate cloudflare/pint attendue"
    assert "nom: pint" in t and "membre: pint-linux-amd64" in t, "entrée outils_binaires pint (membre à la racine) attendue"
    assert re.search(r'releases/download/v\{\{ pint_version \}\}/pint-\{\{ pint_version \}\}-linux-amd64\.tar\.gz', t)


def test_config_pint_cible_le_check_serie():
    """La config pint nomme un serveur Prometheus : sans lui, promql/series (le sélecteur mort) ne peut pas jouer."""
    cfg = _lire("ci/pint/.pint.hcl")
    assert re.search(r'prometheus\s+"empire"\s*\{', cfg), "bloc prometheus « empire » attendu"
    assert "9095" in cfg, "l'adresse du Prometheus du cluster (port 9095) est attendue"
    assert "promql/series" in cfg, "la config doit documenter la vérification reine promql/series"


def test_workflow_pint_rend_et_lint():
    """Le workflow CI rend les règles et lance pint (barrière hors-ligne dure + étage en ligne gardé)."""
    wf = _lire(".github/workflows/pint.yml")
    assert "ci/pint/lint.sh --offline" in wf, "l'étage hors-ligne (barrière dure) doit tourner sur chaque PR"
    assert "vars.PINT_ONLINE" in wf, "l'étage en ligne (sélecteur mort) doit être gardé par vars.PINT_ONLINE"
    assert "cloudflare/pint/releases/download" in wf, "le workflow télécharge pint depuis les releases officielles"


def test_rules_diff_isole_les_regles_changees(tmp_path):
    """rules_diff.py ne renvoie QUE les règles que la tête ajoute/modifie (sélecteur mort qu'on vient d'introduire)."""
    base = tmp_path / "base.yml"
    tete = tmp_path / "tete.yml"
    base.write_text(
        "groups:\n  - name: g\n    rules:\n"
        "      - record: vieux\n        expr: up == 0\n", encoding="utf-8")
    tete.write_text(
        "groups:\n  - name: g\n    rules:\n"
        "      - record: vieux\n        expr: up == 0\n"
        "      - alert: Neuf\n        expr: probe_success{instance=\"127.0.0.1:4200\"} == 0\n", encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(RACINE, "ci/pint/rules_diff.py"), str(base), str(tete)],
                       capture_output=True, text=True)
    assert r.returncode == 0, "rules_diff.py doit exister et réussir : " + r.stderr
    assert "Neuf" in r.stdout and "127.0.0.1:4200" in r.stdout, "la règle neuve doit figurer dans la sortie"
    assert "vieux" not in r.stdout, "une règle inchangée ne doit PAS figurer dans la sortie"
    # base == tête -> aucune règle changée
    r2 = subprocess.run([sys.executable, os.path.join(RACINE, "ci/pint/rules_diff.py"), str(tete), str(tete)],
                        capture_output=True, text=True)
    assert r2.returncode == 0 and "Neuf" not in r2.stdout, "sans changement, la sortie ne liste aucune règle"
