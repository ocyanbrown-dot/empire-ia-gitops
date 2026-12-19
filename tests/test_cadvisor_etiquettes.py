"""Module 357 Prometheus, objectif prometheus-collecte (issue #369) : la cible cAdvisor de la tour échouait (« context
deadline exceeded », puis OOM le 19/12 23:05Z). Cause : cAdvisor copie chaque étiquette Docker (container_label_*) sur
chaque série, /metrics de 31,9 Mo pour 9 797 séries, 18 à 27 s par collecte pour un délai de 10 s.
Rouge sur main : le job cadvisor ne passe pas --store_container_labels=false."""
import os
import re

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def options_communes():
    t = lire("nomad", "jobs", "cadvisor.nomad.hcl")
    bloc = re.search(r"cadvisor_args = \[(.*?)\n  \]", t, re.S).group(1)
    return re.findall(r'^\s*"([^"]+)"', bloc, re.M)


def test_etiquettes_docker_non_copiees_sur_chaque_serie():
    assert "--store_container_labels=false" in options_communes()


def test_aucune_liste_blanche_qui_remettrait_des_etiquettes():
    assert not any(o.startswith("--whitelisted_container_labels") for o in options_communes())


def test_options_communes_aux_deux_groupes():
    t = lire("nomad", "jobs", "cadvisor.nomad.hcl")
    assert t.count("local.cadvisor_args") >= 2


def test_rien_ne_lit_les_etiquettes_docker():
    trouves = []
    for dossier in ("roles", "slo", "nomad", "outils", "backstage"):
        for racine, _, fichiers in os.walk(os.path.join(RACINE, dossier)):
            if "node_modules" in racine:
                continue
            for nom in fichiers:
                chemin = os.path.join(racine, nom)
                if nom == "cadvisor.nomad.hcl":  # le commentaire qui explique la coupure
                    continue
                try:
                    with open(chemin, encoding="utf-8") as f:
                        if "container_label_" in f.read():
                            trouves.append(chemin)
                except (UnicodeDecodeError, OSError):
                    pass
    assert trouves == []
