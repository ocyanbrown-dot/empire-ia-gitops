"""19/12 (docs/erreurs_connues/gitops_racine.md ligne 7) : le passage root de la tour échoue à son essai à blanc et son
résumé (/var/log/empire-gitops-racine, 0750 root) est illisible par godadmin ; toute réparation du script root attend un
passage root réussi. Le job Nomad racine-releve lit ce résumé sans attendre (root par l'agent Nomad, lecture seule) et
n'en publie que des extraits (jamais --diff ni journal entier : de la configuration rendue peut s'y trouver). Le premier
play de site.yml le recopie dans etat/racine_releve_tour.txt sur le VPS, par l'API officielle de Nomad, sans pouvoir
faire échouer le passage (any_errors_fatal)."""
import json
import os
import re
import shutil
import subprocess

import pytest
import yaml

from conftest import RACINE

JOB = os.path.join(RACINE, "nomad/jobs/racine-releve.nomad.hcl")
PREMIER_PLAY = "Contrôleur, début du passage lancé par la tour"
NOMAD = "/tmp/nomadbin/nomad"


def _job():
    assert os.path.isfile(JOB), "nomad/jobs/racine-releve.nomad.hcl absent"
    return open(JOB, encoding="utf-8").read()


def _script():
    """Le texte passé à /bin/sh -c (heredoc de args)."""
    m = re.search(r'args\s*=\s*\["-c",\s*<<-EOF\n(.*?)\n\s*EOF', _job(), re.S)
    assert m, "commande /bin/sh -c en heredoc introuvable"
    return m.group(1)


def _taches_premier_play():
    plays = yaml.safe_load(open(os.path.join(RACINE, "site.yml"), encoding="utf-8"))
    return [p for p in plays if p.get("name") == PREMIER_PLAY][0]["tasks"]


def test_job_batch_periodique_15_min_priorite_basse():
    job = _job()
    assert re.search(r'(?m)^job "racine-releve"', job)
    assert re.search(r'(?m)^\s*type\s*=\s*"batch"', job)
    periodic = re.search(r"(?s)periodic\s*\{(.*?)\}", job)
    assert periodic, "pas de bloc periodic"
    assert '"*/15 * * * *"' in periodic.group(1)
    assert "America/Toronto" in periodic.group(1)
    assert re.search(r"prohibit_overlap\s*=\s*true", periodic.group(1))
    assert int(re.search(r"(?m)^\s*priority\s*=\s*(\d+)", job).group(1)) < 50


def test_raw_exec_sous_root_sans_user_ni_telechargement():
    job = _job()
    assert re.search(r'driver\s*=\s*"raw_exec"', job)
    assert not re.search(r'(?m)^\s*user\s*=', job), "root (utilisateur de l'agent) est nécessaire pour lire le journal 0750"
    assert "artifact" not in re.sub(r"(?m)#.*$", "", job), "aucun téléchargement : sh et awk d'Ubuntu suffisent"
    assert re.search(r"memory_max\s*=\s*\d+", job)


def test_contrainte_tour_avec_sa_raison():
    lignes = _job().splitlines()
    blocs = [i for i, l in enumerate(lignes) if l.strip() == "constraint {"]
    assert len(blocs) == 1
    i = blocs[0]
    assert re.match(r"\s*# contrainte : .*(/var/log/empire-gitops-racine|journal)", lignes[i - 1])
    assert 'attribute = "${node.unique.name}"' in lignes[i + 1] and 'value     = "tour"' in lignes[i + 2]


def test_extraits_seulement_jamais_diff_ni_journal_entier():
    s = _script()
    assert "--diff" not in s
    # Les journaux d'Ansible ne sont lus que par awk ; seul dernier.txt (déjà réduit par le script root) est recopié.
    assert not re.search(r"\bcat\b", s)
    assert re.search(r'head -n \d+ "\$J/dernier\.txt" \| cut -c1-300', s)
    for journal in ("essai.log", "application.log"):
        assert 'extrait "$J/%s"' % journal in s
    assert "substr($0, 1, 300)" in s and "n < 5" in s
    # Lignes d'échec prises seulement en début de ligne : une ligne de --diff (+, -, espace) ne passe jamais.
    assert "/^(fatal|failed): \\[/" in s
    assert '"$NOMAD_ALLOC_DIR/data/racine.txt"' in s
    assert "== essai à blanc" in s and "== application" in s and "absent : " in s


@pytest.mark.skipif(not shutil.which("awk"), reason="awk absent")
def test_extrait_rendu_sur_un_faux_journal(tmp_path):
    journal = tmp_path / "log"
    journal.mkdir()
    (tmp_path / "alloc" / "data").mkdir(parents=True)
    (journal / "dernier.txt").write_text("essai à blanc : tour : ok=40 failed=1\n", encoding="utf-8")
    (journal / "essai.log").write_text(
        "TASK [bpftune : Archive lue] ****\nok: [tour]\n"
        "TASK [docker_data_root : Preuve] ****\n"
        "--- before: /etc/docker/daemon.json\n"
        "+fatal: [tour]: SECRET_DE_DIFF\n"
        "+    \"data-root\": \"SECRET_DE_DIFF\"\n"
        "fatal: [tour]: FAILED! => {\"msg\": \"Permission denied\"}\n"
        "PLAY RECAP ****\n"
        "tour                       : ok=40   changed=3    unreachable=0    failed=1    skipped=2    rescued=0    ignored=0\n",
        encoding="utf-8")
    script = _script().replace("/var/log/empire-gitops-racine", str(journal))
    subprocess.run(["sh", "-c", script], check=True, env={"NOMAD_ALLOC_DIR": str(tmp_path / "alloc"), "PATH": os.environ["PATH"]})
    sortie = (tmp_path / "alloc" / "data" / "racine.txt").read_text(encoding="utf-8")
    assert "SECRET_DE_DIFF" not in sortie and "daemon.json" not in sortie
    assert "TASK [docker_data_root : Preuve]\nfatal: [tour]: FAILED!" in sortie
    essai = sortie.split("== essai à blanc", 1)[1].split("== application", 1)[0]
    assert "Archive lue" not in essai  # l'extrait d'échecs ne garde que la tâche fautive
    assert re.search(r"(?m)^tour +: ok=40", sortie)
    assert "absent : %s/application.log" % journal in sortie


@pytest.mark.skipif(not os.access(NOMAD, os.X_OK), reason="nomad local absent")
def test_job_valide_pour_nomad():
    r = subprocess.run([NOMAD, "job", "run", "-output", JOB], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    tache = json.loads(r.stdout)["Job"]["TaskGroups"][0]["Tasks"][0]
    assert tache["Config"]["command"] == "/bin/sh" and tache["User"] == ""


def test_premier_play_recopie_le_releve_dans_etat():
    """19/12 12:00Z : l'API fs de Nomad répondait « state for allocation not found on client » (le client de la tour, au
    disque au-dessus de 80 %, efface aussitôt les allocations finies). Le relevé est lu dans /var/lib/empire-ia de la
    tour, comme les autres bilans root, et plus par /v1/client/fs/cat."""
    taches = _taches_premier_play()
    assert not [t for t in taches if "alloc/data/racine.txt" in str(t.get("ansible.builtin.uri", {}).get("url", ""))]
    lecture = [t for t in taches if "/var/lib/empire-ia/racine_releve_tour.txt" in str(t.get("loop", ""))]
    assert len(lecture) == 1, "relevé lu avec les bilans de la tour (slurp)"
    assert lecture[0].get("delegate_to") == "tour" and lecture[0].get("failed_when") is False
    assert "'dest': 'racine_releve_tour.txt'" in str(lecture[0]["loop"])


def test_job_ecrit_une_copie_hors_allocation():
    job = open(JOB, encoding="utf-8").read()
    assert 'install -m 0644 "$S" "$P/racine_releve_tour.txt.neuf"' in job
    assert "P=/var/lib/empire-ia" in job


def test_erreurs_connues_nomment_le_job():
    nomad = open(os.path.join(RACINE, "docs/erreurs_connues/nomad.md"), encoding="utf-8").read()
    assert [l for l in nomad.splitlines() if "raw_exec : aucune limite CPU dure" in l and "racine-releve" in l]
    racine = open(os.path.join(RACINE, "docs/erreurs_connues/gitops_racine.md"), encoding="utf-8").read()
    assert re.search(r"(?m)^\| 7 \|.*racine-releve.*tests/test_racine_releve\.py", racine)


def test_releve_donne_la_fin_du_passage_et_les_arrets_memoire():
    """19/12 13:52Z : l'essai à blanc s'arrête vers 90 s sans fatal ni bilan. Le relevé donne aussi l'historique des fins
    de passage, les dernières lignes d'état de l'essai (jamais --diff), l'état de l'unité et les arrêts pour manque de
    mémoire (noyau, systemd-oomd). Rouge sur main."""
    job = open(JOB, encoding="utf-8").read()
    assert 'tail -n 40 "$J/historique.log"' in job
    assert "grep -E '^(TASK \\[|PLAY \\[|ok: \\[|changed: \\[|skipping: \\[|fatal: \\[|failed: \\[)' \"$J/essai.log\"" in job
    assert "systemctl show empire-gitops-racine.service -p Result -p ExecMainStatus" in job
    assert "journalctl -k --since -6h" in job and "journalctl -u systemd-oomd" in job
