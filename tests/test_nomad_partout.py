"""[F-27] (Ocyan 19/12 03:38Z « pourquoi TOUT TOUT TOUT n'est pas un job nomad? nomad/autoscaler devrait toujours
avoir une grip sur tout au complet. ») : hors de Nomad, il ne reste que le socle (A) qui fait tourner Nomad lui-même,
et les pièces maison (E) qui attendent leur remplaçant officiel. Les agents par machine (B), Hermes (C) et le reste
d'officiel (D) qui tournaient encore hors Nomad sont dans une liste figée qui ne fait que descendre.

Rouge sur main : les quatre catégories d'avant (fichiers-machine, sonde-noyau, cerveau-hermes, entree-internet)
laissaient node_exporter, Falco, restic, le tunnel et la porte de Hermes hors Nomad pour toujours, et ni la liste des
reclassés ni l'inventaire docs/NOMAD_PARTOUT.md n'existaient."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    for d in ("docs", "roles", "ci"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    return copie


def _lignes(regles, chemin):
    return [l for l in regles.lignes_liste(RACINE, chemin)]


def test_seuls_socle_et_maison_hors_nomad(charger):
    regles = charger("ci/regles/regles.py")
    assert regles.CATEGORIES_HORS_NOMAD == ("socle", "maison")
    assert regles.TESTS["hors_nomad_exception"](RACINE) == []
    for l in _lignes(regles, regles.HORS_NOMAD_EXCEPTIONS):
        chemin, categorie, raison = [x.strip() for x in l.split("|")]
        unite = chemin.rsplit("/", 1)[-1].split(":")[-1]
        if categorie == "socle":
            assert regles.RE_SOCLE.search(unite), unite
        else:
            assert regles.RE_ISSUE.search(raison), l


def test_agents_et_hermes_reclasses(charger):
    regles = charger("ci/regles/regles.py")
    reclasses = _lignes(regles, regles.HORS_NOMAD_RECLASSES)
    assert len(reclasses) == regles.RECLASSES_MAX
    chemins = {l.split("|")[0].strip(): l.split("|")[1].strip() for l in reclasses}
    for chemin, lot in (("roles/node_exporter/tasks/main.yml:prometheus-node-exporter.service", "B"),
                        ("roles/falco/templates/falcosidekick.service.j2", "B"),
                        ("roles/ansible_pull/templates/empire-voie-hermes.service.j2", "C"),
                        ("roles/restic_sauvegarde/templates/restic-sauvegarde.timer.j2", "D")):
        assert chemins.get(chemin) == lot, chemin
    exceptions = " ".join(_lignes(regles, regles.HORS_NOMAD_EXCEPTIONS))
    for chemin in chemins:
        assert chemin not in exceptions


def test_ancienne_categorie_refusee(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    copie = _copie(tmp_path / "a")
    (copie / "roles/nouveau/templates").mkdir(parents=True)
    (copie / "roles/nouveau/templates/agent.service.j2").write_text("[Service]\n", encoding="utf-8")
    e = copie / regles.HORS_NOMAD_EXCEPTIONS
    e.write_text(e.read_text(encoding="utf-8")
                 + "roles/nouveau/templates/agent.service.j2 | sonde-noyau | lit le noyau\n", encoding="utf-8")
    assert any("agent.service.j2" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))

    copie = _copie(tmp_path / "b")
    (copie / "roles/nouveau/templates").mkdir(parents=True)
    (copie / "roles/nouveau/templates/agent.service.j2").write_text("[Service]\n", encoding="utf-8")
    e = copie / regles.HORS_NOMAD_EXCEPTIONS
    e.write_text(e.read_text(encoding="utf-8")
                 + "roles/nouveau/templates/agent.service.j2 | socle | pratique\n", encoding="utf-8")
    assert any("socle" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))

    copie = _copie(tmp_path / "c")
    (copie / "roles/nouveau/templates").mkdir(parents=True)
    (copie / "roles/nouveau/templates/agent.service.j2").write_text("[Service]\n", encoding="utf-8")
    e = copie / regles.HORS_NOMAD_EXCEPTIONS
    e.write_text(e.read_text(encoding="utf-8")
                 + "roles/nouveau/templates/agent.service.j2 | maison | sans remplaçant\n", encoding="utf-8")
    assert any("issue" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))

    copie = _copie(tmp_path / "d")
    r = copie / regles.HORS_NOMAD_RECLASSES
    r.write_text(r.read_text(encoding="utf-8")
                 + "roles/nouveau/templates/agent.service.j2 | B | job system agent\n", encoding="utf-8")
    assert any("reclass" in x for x in regles.TESTS["hors_nomad_exception"](str(copie)))


def test_inventaire_et_regle_ecrits():
    focus = open(os.path.join(RACINE, "docs/FOCUS.md"), encoding="utf-8").read()
    assert "[F-27]" in focus and "pourquoi TOUT TOUT TOUT n'est pas un job nomad?" in focus
    assert "docs/NOMAD_PARTOUT.md" in focus
    inv = open(os.path.join(RACINE, "docs/NOMAD_PARTOUT.md"), encoding="utf-8").read()
    for marque in ("## A.", "## B.", "## C.", "## D.", "## E.", "cpu_hard_limit", "raw_exec",
                   "un seul serveur", "hermes-gateway", "node_exporter"):
        assert marque in inv, marque
    rappels = open(os.path.join(RACINE, "docs/RAPPELS.md"), encoding="utf-8").read()
    assert "[R-23]" in rappels and "TOUT TOUT TOUT" in rappels
