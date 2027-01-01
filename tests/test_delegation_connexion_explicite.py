"""Connexion écrite pour chaque machine de l'inventaire (#1070, #1095).

ansible-pull lance ansible-playbook avec « -c local ». Une machine sans ansible_connection hérite alors de « local » :
une tâche déléguée à cette machine tourne sur la tour, sans erreur. Le 01/01 à 21:19Z, toute la préparation de la copie
restic « sur portable1 » (clé, dossier, clé d'hôte) s'est faite sur la tour."""
import glob
import os

import yaml

from conftest import RACINE


def _lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _machines(groupe, parents, sortie):
    for nom, contenu in (groupe or {}).items():
        contenu = contenu or {}
        for machine, variables in (contenu.get("hosts") or {}).items():
            m = sortie.setdefault(machine, {"groupes": set(), "vars": {}})
            m["groupes"].update(parents | {nom})
            m["vars"].update(variables or {})
        _machines(contenu.get("children"), parents | {nom}, sortie)
    return sortie


def test_chaque_machine_a_sa_connexion_ecrite():
    """Rouge sur main : les portables Ubuntu et portable_linux n'ont pas ansible_connection."""
    machines = _machines(_lire("inventory", "hosts.yml"), set(), {})
    assert "empire-ia-portable1" in machines
    sans = []
    for machine, m in machines.items():
        fichiers = [os.path.join("group_vars", g + ".yml") for g in m["groupes"] if g != "all"]
        fichiers.append(os.path.join("host_vars", machine + ".yml"))
        variables = dict(m["vars"])
        for f in fichiers:
            if glob.glob(os.path.join(RACINE, f)):
                variables.update(_lire(f))
        if "ansible_connection" not in variables:
            sans.append(machine)
    assert not sans, f"machines sans ansible_connection : {sorted(sans)}"


def test_copie_portable_verifie_sur_quelle_machine_elle_ecrit():
    """La première tâche de portable.yml refuse d'écrire ailleurs que sur le portable visé."""
    premiere = _lire("roles", "restic_sauvegarde", "tasks", "portable.yml")[0]["block"][0]
    assert premiere["ansible.builtin.command"] == "hostname"
    assert premiere["delegate_to"] == "{{ restic_portable_cible }}"
    assert "restic_portable_cible" in premiere["failed_when"]
