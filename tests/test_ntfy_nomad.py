"""ntfy en job Nomad (74, lot D de docs/NOMAD_PARTOUT.md).

Rouge sur main : ntfy tourne dans un conteneur Docker hors de Nomad, aucun job ne le porte. Vert : job ntfy, image
officielle figée, bornes dures, données et adresse de l'ancien conteneur gardées, aucun démarrage avant la bascule.
Ce test lit les fichiers ; il ne prouve pas que ntfy tourne (preuve : canari-ntfy, après la bascule)."""
import json
import os
import re

import yaml

from conftest import RACINE

JOB = "nomad/jobs/ntfy.nomad.hcl"


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _cpu(chemin):
    return sum(int(x) for x in re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)", _lire(chemin)))


def test_image_officielle_figee_vue_par_renovate():
    job = _lire(JOB)
    assert 'image = "binwiederhier/ntfy:${local.ntfy_image}"' in job
    cfg = json.loads(_lire("renovate.json"))
    nomad = [m for m in cfg["customManagers"] if any("nomad" in p for p in m["managerFilePatterns"])][0]
    vus = [m for s in nomad["matchStrings"] for m in re.finditer(s.replace("(?<", "(?P<"), job)
           if m.groupdict().get("currentDigest")]
    assert [m.group("depName") for m in vus] == ["binwiederhier/ntfy"]
    assert re.fullmatch(r"v\d+\.\d+\.\d+", vus[0].group("currentValue")), "version exacte, jamais latest"


def test_processeur_et_memoire_bornes():
    job = _lire(JOB)
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true$", job)
    assert re.search(r"(?m)^\s*memory\s*=\s*\d+$", job) and re.search(r"(?m)^\s*memory_max\s*=\s*\d+$", job)
    # 1400 MHz libres sur le VPS sous son plafond (lu dans Nomad le 21/12, voir porte-litellm.nomad.hcl).
    assert _cpu(JOB) + _cpu("nomad/jobs/porte-litellm.nomad.hcl") <= 1400


def test_donnees_de_l_ancien_conteneur_jamais_recreees():
    job = _lire(JOB)
    montages = dict(re.findall(r'mount \{\s*type\s*=\s*"bind"\s*source\s*=\s*"\$\{(\w+)\}"\s*target\s*=\s*"([^"]+)"', job))
    # Disposition réelle de l'ancien conteneur (docker inspect ntfy, 22/12) : un fichier de config en lecture seule et le
    # seul dossier de données (cache.db des messages, user.db des comptes, tous deux sous /var/lib/ntfy par server.yml).
    assert montages == {"BASCULE_SOURCE_SERVERYML": "/etc/ntfy/server.yml", "BASCULE_SOURCE_DATA": "/var/lib/ntfy"}
    # Le fichier de config est monté en lecture seule.
    assert re.search(r'source\s*=\s*"\$\{BASCULE_SOURCE_SERVERYML\}"\s*target\s*=\s*"/etc/ntfy/server.yml"\s*readonly\s*=\s*true', job)
    # « volumes » créerait une source vide à la place d'une source absente.
    assert not re.search(r"(?m)^\s*volumes\s*=", job)
    # Sans server.yml, ntfy doit refuser de démarrer, pas s'ouvrir à tous (auth-default-access).
    assert '["serve", "--config", "/etc/ntfy/server.yml"]' in job


def test_sonde_de_sante_a_l_adresse_que_les_autres_lisent():
    job = _lire(JOB)
    adresse = re.search(r'(?m)^\s*ntfy_adresse = "([\d.]+)"', job).group(1)
    assert "'http://%s'" % adresse in yaml.safe_load(_lire("host_vars/vps.yml"))["ntfy_local_url"]
    assert re.search(r"(?m)^\s*ipv4_address\s*=\s*local\.ntfy_adresse$", job)
    service = job.split("service {", 1)[1].split("update {", 1)[0]
    assert re.search(r"address\s*=\s*local\.ntfy_adresse", service) and re.search(r'port\s*=\s*"80"', service)
    assert re.search(r'type\s*=\s*"http"\s*path\s*=\s*"/v1/health"', service) and "check_restart {" in service
    # Aucun port publié : ce serait sur l'IP publique du VPS.
    assert not re.search(r"(?m)^\s*network \{", job)


def test_rien_ne_demarre_avant_la_bascule():
    """Chaque ${BASCULE_*} du job vient de la variable nomad/jobs/ntfy, lue par un gabarit qui l'attend."""
    job = _lire(JOB)
    gabarit = re.search(r'\{\{ with nomadVar "nomad/jobs/ntfy" \}\}(.*?)\{\{ end \}\}', job, re.S).group(1)
    assert 'nomadVarExists "nomad/jobs/ntfy"' not in job, "la tâche démarrerait à côté de l'ancien conteneur"
    donnees = set(re.findall(r"(BASCULE_\w+)=\{\{ \.\w+ \}\}", gabarit))
    assert donnees and donnees == set(re.findall(r"\$\{(BASCULE_\w+)\}", job))


def test_vps_et_sa_raison():
    job = _lire(JOB)
    assert re.search(r"(?m)^# vps : \S", job)
    assert re.search(r'# contrainte : [^\n]+\n\s*constraint \{\s*attribute = "\$\{node\.unique\.name\}"\s*value\s*= "vps"', job)


def test_pannes_connues_chacune_avec_son_ticket_officiel():
    lignes = [l for l in _lire("docs/erreurs_connues/ntfy.md").splitlines() if re.match(r"\|\s*\d+\s*\|", l)]
    assert lignes
    ticket = re.compile(r"https://github\.com/(binwiederhier/ntfy|hashicorp/nomad)/issues/\d+")
    assert [l[:60] for l in lignes if not ticket.search(l)] == []
