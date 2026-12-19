"""114 Trivy (aquasecurity/trivy), DÉCIDÉ au registre : chaque machine Linux est scannée chaque jour pour ses failles
connues, par un job Nomad placé par Nomad ([R-18], [F-25]) et pas par une unité systemd posée sur une machine. Le
résultat doit finir lisible dans etat/trivy.txt sur le VPS (dossier lu par Ocyan), sans script maison : rapport JSON de
Trivy, lu par l'API officielle de Nomad dans le premier play de site.yml, résumé en Jinja. Ce premier play a
any_errors_fatal : chaque lecture a un délai et ne peut pas faire échouer le passage."""
import re

import yaml

from conftest import RACINE

JOB = RACINE + "/nomad/jobs/trivy.nomad.hcl"
PREMIER_PLAY = "Contrôleur, début du passage lancé par la tour"


def _job():
    return open(JOB, encoding="utf-8").read()


def _taches_premier_play():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    return [p for p in plays if p.get("name") == PREMIER_PLAY][0]["tasks"]


def test_job_sysbatch_periodique_quotidien_sans_chevauchement():
    job = _job()
    assert re.search(r'(?m)^\s*type\s*=\s*"sysbatch"', job)
    periodic = re.search(r"(?s)periodic\s*\{(.*?)\}", job)
    assert periodic, "pas de bloc periodic"
    assert re.search(r'crons\s*=\s*\["\d+ \d+ \* \* \*"\]', periodic.group(1)), "pas une fois par jour"
    assert "America/Toronto" in periodic.group(1)
    assert re.search(r"prohibit_overlap\s*=\s*true", periodic.group(1))
    assert int(re.search(r"(?m)^\s*priority\s*=\s*(\d+)", job).group(1)) < 50, "priorité pas basse"


def test_version_figee_avec_annotation_renovate():
    # Format du gestionnaire « Versions figées dans les jobs Nomad » de renovate.json.
    assert re.search(r"# renovate: datasource=github-releases depName=aquasecurity/trivy( extractVersion=\S+)?\n"
                     r"\s*[a-z_]+\s*=\s*\"\d+\.\d+\.\d+\"", _job())


def test_artifact_officiel_avec_somme_de_controle():
    job = _job()
    artifact = re.search(r"(?s)artifact\s*\{(.*?)\n      \}", job)
    assert artifact, "pas de bloc artifact"
    a = artifact.group(1)
    assert "https://github.com/aquasecurity/trivy/releases/download/" in job
    assert re.search(r'checksum\s*=\s*"(sha256:[0-9a-f]{64}|file:\$\{local\.trivy_depot\}/trivy_\$\{local\.trivy_version\}'
                     r'_checksums\.txt)"', a), "archive sans somme officielle"


def test_chaque_contrainte_a_sa_raison():
    lignes = _job().splitlines()
    blocs = [i for i, ligne in enumerate(lignes) if re.match(r"\s*constraint\s*\{", ligne)]
    assert blocs, "aucune contrainte : le binaire Linux serait posé sur le portable Windows"
    for i in blocs:
        assert re.match(r"\s*# contrainte : \S", lignes[i - 1]), "contrainte sans « # contrainte : » ligne %d" % (i + 1)
    # Aucune machine imposée ([F-25]) : ni nom, ni appareil, ni classe, ni pool.
    assert not re.search(r"node\.unique\.|meta\.appareil|attr\.unique\.hostname|node\.class|node_pool", _job())


def test_plafonds_et_reglages_du_scan():
    job = _job()
    assert 'GOMAXPROCS = "1"' in job and '"--parallel", "1"' in job
    assert '"--timeout", "45m"' in job
    assert '"--cache-dir", "/home/godadmin/.cache/trivy"' in job
    assert '"--disable-telemetry"' in job
    assert '"--output", "${NOMAD_ALLOC_DIR}/data/trivy.json"' in job
    assert re.search(r"memory_max\s*=\s*\d+", job)


def test_premier_play_copie_le_resultat_dans_etat_trivy():
    taches = _taches_premier_play()
    lectures = [t for t in taches if "ansible.builtin.uri" in t and "trivy" in str(t["ansible.builtin.uri"].get("url", ""))]
    assert len(lectures) == 2, "allocations du job puis rapport de chaque machine, par l'API de Nomad"
    assert "/v1/client/fs/cat/" in lectures[1]["ansible.builtin.uri"]["url"]
    for t in lectures:
        assert t.get("failed_when") is False, t["name"]
        assert isinstance(t.get("timeout"), int) and 0 < t["timeout"] <= 300, t["name"]
    copie = [t for t in taches if str(t.get("ansible.builtin.copy", {}).get("dest", "")).endswith("/etat/trivy.txt")]
    assert len(copie) == 1, "le résultat n'est pas recopié dans etat/trivy.txt"
    c = copie[0]
    assert c.get("failed_when") is False
    assert c.get("ignore_errors") is True, "une erreur de modèle Jinja arrêterait le passage (any_errors_fatal)"
    assert "CRITICAL" in c["ansible.builtin.copy"]["content"] and "FixedVersion" in c["ansible.builtin.copy"]["content"]


def test_pannes_connues_ecrites():
    t = open(RACINE + "/docs/erreurs_connues/trivy.md", encoding="utf-8").read()
    assert t.startswith("# Erreurs connues : Trivy (aquasecurity/trivy)")
    assert "Version figée : 0." in t and "| # | panne connue |" in t
