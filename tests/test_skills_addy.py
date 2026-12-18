"""Les skills d'Addy Osmani (addyosmani/agent-skills) entrent dans le savoir d'Hermes, sous la bible de Matt Pocock.

Demande d'Ocyan 18/12 21:21Z (issue #178) : « here's more to add to the knowloedge foundation:
https://github.com/addyosmani/agent-skills + extract this transcript ». Règle [R-14] : mattpocock/skills est la bible ;
un second paquet ne doit pas mettre deux skills en concurrence sur le même travail (déclenchement par erreur, contexte
gonflé, conseil d'Addy Osmani lui-même : adoption graduelle). Défaut sur main : aucun skill d'Addy, et la copie pour
Hermes envoie tout .claude/skills dans le seul dossier mattpocock, donc un second paquet y serait mélangé.
"""
import json
import os

import yaml

from conftest import RACINE

ADDY = "addyosmani/agent-skills"
# Doublons d'un skill de Matt Pocock, laissés hors installation : Pocock d'abord ([R-14]).
DOUBLONS_POCOCK = {
    "test-driven-development": "tdd",
    "debugging-and-error-recovery": "diagnosing-bugs",
    "code-review-and-quality": "code-review",
    "interview-me": "grill-me",
    "spec-driven-development": "to-spec",
    "planning-and-task-breakdown": "to-tickets",
    "incremental-implementation": "implement",
    "using-agent-skills": "(routage propre à Addy, remplacé par [R-14])",
}


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def verrou():
    return json.loads(lire("skills-lock.json"))["skills"]


def test_skills_addy_figes_et_copies():
    addy = {k: v for k, v in verrou().items() if v["source"] == ADDY}
    assert len(addy) >= 15, "skills d'Addy Osmani absents de skills-lock.json"
    assert {v["commit"] for v in addy.values()} == {"57d90c8b288b6d87787e6451f24af6e095ef4488"}
    for nom in addy:
        assert os.path.isfile(os.path.join(RACINE, ".claude/skills", nom, "SKILL.md")), nom


def test_aucun_doublon_de_la_bible_pocock():
    installes = set(verrou())
    assert not installes & set(DOUBLONS_POCOCK), "un skill d'Addy double un skill de Matt Pocock"
    for remplacant in ("tdd", "diagnosing-bugs", "code-review", "grill-me", "to-spec", "to-tickets", "implement"):
        assert remplacant in installes


def test_hermes_lit_un_dossier_par_paquet():
    defauts = yaml.safe_load(lire("roles/hermes_config/defaults/main.yml"))
    dossiers = [defauts.get(d.strip("{} "), d) for d in defauts["hermes_reglages"]["skills"]["external_dirs"]]
    assert any("mattpocock" in d for d in dossiers) and any("addyosmani" in d for d in dossiers), dossiers
    taches = yaml.safe_load(lire("roles/hermes_config/tasks/main.yml"))
    copies = [t for t in taches if "ansible.builtin.copy" in t and ".claude/skills" in str(t["ansible.builtin.copy"])]
    assert copies, "aucune copie des skills pour Hermes"
    for t in copies:
        assert "skills-lock.json" in str(t.get("loop", "")), "la copie doit suivre skills-lock.json, un dossier par source"
        assert "item.value.source" in str(t["ansible.builtin.copy"]["dest"])


def test_regle_pocock_d_abord_ecrite():
    for chemin in ("CLAUDE.md", "AGENTS.md", "docs/REGLES_PRODUCTION.md"):
        texte = lire(chemin)
        assert ADDY in texte, chemin
        assert "Pocock d'abord" in texte, chemin


def test_index_du_savoir_charge_dans_soul():
    defauts = yaml.safe_load(lire("roles/hermes_config/defaults/main.yml"))
    assert "savoir/INDEX.md" in defauts.get("hermes_journal_fichiers", []), "notes de la vidéo absentes de SOUL.md"
