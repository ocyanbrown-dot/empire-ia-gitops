"""Le personnel d'Ocyan sort du dépôt public et Hermes le charge depuis le dépôt privé (issue #171).

Règle (Ocyan 18/12 10:03Z, docs/FOCUS.md [F-15]) : ce qui est personnel ne va jamais dans ce dépôt, public depuis le
18/12 ; il va dans le dépôt privé empire-ia-journal, que Hermes doit lire. Défaut trouvé par l'audit de Claude Duet
(18/12, issue #168) : les rappels R-02 (portables de son père) et R-03 (Eversell, ce qu'il paie) et les sections
Production étaient dans le dépôt public, et aucun vérificateur ne prouvait que Hermes lit le dépôt privé.
"""
import os

import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def taches_hermes():
    return yaml.safe_load(lire("roles/hermes_config/tasks/main.yml"))


def test_rien_de_personnel_dans_les_regles_publiques():
    rappels = lire("docs/RAPPELS.md")
    regles = lire("docs/REGLES_PRODUCTION.md")
    assert "mon père" not in rappels, "R-02 (famille) encore dans le dépôt public"
    assert "eversell" not in rappels.lower(), "R-03 (ce qu'il paie) encore dans le dépôt public"
    assert "\n### Production\n" not in regles, "section Production encore dans le dépôt public"
    assert "JAMAIS sur les visages" not in regles


def test_hermes_charge_le_journal_prive_dans_soul():
    taches = taches_hermes()
    defauts = yaml.safe_load(lire("roles/hermes_config/defaults/main.yml"))
    depot = defauts.get("hermes_journal_depot", "")
    assert depot.endswith("/empire-ia-journal")
    clones = [t for t in taches if "ansible.builtin.git" in t
              and "hermes_journal_depot" in str(t["ansible.builtin.git"].get("repo", ""))]
    assert clones, "aucune tâche ne clone le dépôt privé empire-ia-journal"
    assert all(t.get("no_log") is True for t in clones), "le clone passe le jeton : no_log obligatoire"
    assert all("battements" in t.get("tags", []) for t in clones), "le journal doit se relire à chaque battement"
    blocs = [t for t in taches if "ansible.builtin.blockinfile" in t
             and "SOUL.md" in t["ansible.builtin.blockinfile"].get("path", "")
             and "JOURNAL PRIVÉ" in t["ansible.builtin.blockinfile"].get("marker", "")]
    assert blocs, "aucun bloc JOURNAL PRIVÉ écrit dans SOUL.md"
    assert "Version du journal" in blocs[0]["ansible.builtin.blockinfile"]["block"]
    assert "battements" in blocs[0].get("tags", [])
    assert {"PREFERENCES_OCYAN.md", "RAPPELS_PRIVES.md"} <= set(defauts["hermes_journal_fichiers"])


def test_sonde_journal_prive_charge():
    taches = taches_hermes()
    sondes = [t for t in taches if "journal-prive-charge" in str(t.get("ansible.builtin.command", ""))
              or "journal-prive-charge" in str(t.get("loop", ""))]
    assert sondes, "aucune tâche ne pousse la sonde journal-prive-charge"
    assert "journal-prive-charge" in lire("roles/gatus_preuves/templates/50-lot9b.yaml.j2")
