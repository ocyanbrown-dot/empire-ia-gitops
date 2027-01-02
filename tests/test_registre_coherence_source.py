"""Module 48 registre-coherence : la sonde de cohérence registre<->live DOIT lire le registre DÉPLOYÉ par le
réconciliateur (~/.cache/empire-ia-gitops-tour, branche valide = origin/main), jamais le checkout de développement
~/empire-ia-gitops.

Ce checkout de dev sert à créer des worktrees (CLAUDE.md) : il est sur une branche quelconque, en retard et sale, donc
il DIVERGE de la vérité déployée. Le lire faisait voir un faux écart (un orphelin) en continu -> le SLO
registre-coherence ratait 100 % -> #48 épinglé DEGRADE à 4.0. Précédent : derive-nomad.nomad.hcl lit déjà le clone du
réconciliateur.

Invariant verrouillé (rouge-vert) : ROUGE sur la base (ancien chemin = checkout de dev), VERT sur la tête."""
import re

from conftest import RACINE

HCL = RACINE + "/nomad/jobs/registre-coherence.nomad.hcl"


def _registre_path():
    texte = open(HCL, encoding="utf-8").read()
    m = re.search(r'^\s*REGISTRE\s*=\s*"([^"]+)"', texte, re.M)
    assert m, "ligne d'affectation REGISTRE introuvable dans le HCL"
    return m.group(1)


def test_registre_lit_le_clone_du_reconciliateur():
    assert _registre_path() == "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"


def test_registre_ne_lit_pas_le_checkout_de_dev():
    # le checkout de dev (~/empire-ia-gitops/docs/...) diverge et produit un faux écart : interdit comme source.
    assert _registre_path() != "/home/godadmin/empire-ia-gitops/docs/SLO_MODULES.json"
