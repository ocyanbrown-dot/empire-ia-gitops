"""Helper ci/tour/depot-local.sh : garantit que le git lourd va sur le disque LOCAL du
nœud, JAMAIS sur ~/travail (l'export NFS servi par la tour, racine du peg).

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : echoue sur main (script absent),
passe ici. Teste les invariants NFS du script shell par lecture de texte (pas d'execution,
car c'est du bash) :
- set -euo pipefail (arret sur erreur)
- destination basee sur $NOMAD_ALLOC_DIR / $TMPDIR / /tmp (disque local de l'alloc)
- REFUS explicite si la destination tombe sous ~/travail (NFS)
- aucune commande git ne cible ~/travail en dur
C'est ce qui empeche un agent de recloner le depot sur le NFS et de re-pegger la tour.
"""
import os
import re

from conftest import RACINE

SCRIPT = RACINE + "/ci/tour/depot-local.sh"


def _texte():
    with open(SCRIPT, encoding="utf-8") as f:
        return f.read()


def test_script_existe_et_executable():
    assert os.path.isfile(SCRIPT), SCRIPT
    assert os.access(SCRIPT, os.X_OK), "doit etre executable (chmod +x)"


def test_arret_sur_erreur():
    assert "set -euo pipefail" in _texte()


def test_destination_disque_local():
    assert "NOMAD_ALLOC_DIR" in _texte(), "doit viser le disque local de l'alloc Nomad"


def test_refuse_destination_sous_travail_nfs():
    t = _texte()
    assert "travail" in t and ("REFUS" in t or "exit 3" in t), \
        "doit refuser une destination sous ~/travail (NFS)"


def test_aucune_commande_git_dans_travail():
    # On ignore les commentaires : seules les vraies commandes git comptent.
    lignes = [l for l in _texte().splitlines() if not l.lstrip().startswith("#")]
    code = "\n".join(lignes)
    assert not re.search(r"git\s+(clone|-C)[^\n]*/travail", code), \
        "aucune commande git ne doit cibler ~/travail en dur"
