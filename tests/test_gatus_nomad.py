"""Gatus en job Nomad (le sondeur de preuves, FOCUS point 3, #239, lot D de docs/NOMAD_PARTOUT.md).

Rouge sur main : Gatus tourne dans un conteneur Docker posé à la main (aucun rôle, aucun job), hors Nomad. Vert : job
gatus, image officielle épinglée par empreinte, réseau host qui garde 127.0.0.1:8090, conf.d et volume de données de
l'ancien conteneur gardés, variables mortes dégagées, aucun démarrage avant la bascule. Ce test lit les fichiers ; il ne
prouve pas que Gatus tourne (preuve : /health et les lecteurs de 8090, après la bascule)."""
import json
import os
import re

from conftest import RACINE

JOB = "nomad/jobs/gatus.nomad.hcl"
# Empreinte relue en direct sur le conteneur qui tourne (docker inspect gatus / docker image inspect, 22/12).
EMPREINTE = "sha256:6bde4cf35335699e364655970f9d0d0c09eac35e4e7b2fdfe6919a5eaca73c44"


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _cpu(chemin):
    return sum(int(x) for x in re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)", _lire(chemin)))


def test_image_officielle_figee_par_empreinte_vue_par_renovate():
    job = _lire(JOB)
    assert re.search(r'image\s*=\s*"ghcr\.io/twin/gatus:\$\{local\.gatus_image\}"', job)
    cfg = json.loads(_lire("renovate.json"))
    nomad = [m for m in cfg["customManagers"] if any("nomad" in p for p in m["managerFilePatterns"])][0]
    vus = [m for s in nomad["matchStrings"] for m in re.finditer(s.replace("(?<", "(?P<"), job)
           if m.groupdict().get("currentDigest")]
    assert [m.group("depName") for m in vus] == ["ghcr.io/twin/gatus"]
    # L'empreinte est le vrai épinglage (= exactement l'image qui tourne). L'étiquette reste « latest » car l'image
    # officielle n'en porte pas d'autre ; Renovate monte quand même l'empreinte.
    assert vus[0].group("currentDigest") == EMPREINTE
    assert vus[0].group("currentValue") == "latest"


def test_processeur_et_memoire_bornes():
    job = _lire(JOB)
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true$", job)
    assert re.search(r"(?m)^\s*memory\s*=\s*\d+$", job) and re.search(r"(?m)^\s*memory_max\s*=\s*\d+$", job)
    # Les trois jobs de la migration (gatus, ntfy redimensionné, porte-litellm) tiennent dans ~1400 MHz : le reste des
    # 2200 allouables du VPS (plafond 55 % qui garde Hermes) va à cAdvisor (400) et aux autres (~400).
    assert _cpu(JOB) + _cpu("nomad/jobs/ntfy.nomad.hcl") + _cpu("nomad/jobs/porte-litellm.nomad.hcl") <= 1400


def test_reseau_host_garde_la_boucle_locale_que_les_autres_lisent():
    job = _lire(JOB)
    assert re.search(r'(?m)^\s*gatus_adresse = "127\.0\.0\.1"', job)
    assert re.search(r'(?m)^\s*network_mode\s*=\s*"host"$', job)
    service = job.split("service {", 1)[1].split("update {", 1)[0]
    assert re.search(r"address\s*=\s*local\.gatus_adresse", service) and re.search(r'port\s*=\s*"8090"', service)
    assert re.search(r'type\s*=\s*"http"\s*path\s*=\s*"/health"', service) and "check_restart {" in service
    # Aucun port publié : ce serait sur l'IP publique du VPS. Le réseau host garde 127.0.0.1:8090 pour le tunnel
    # gatus-vers-tour, falcosidekick et le webhook d'alerte local.
    assert not re.search(r"(?m)^\s*network \{", job)


def test_donnees_de_l_ancien_conteneur_jamais_recreees():
    job = _lire(JOB)
    # conf.d en lecture seule (réécrit par le rôle gatus_preuves sur l'hôte), volume nommé de gatus.db en écriture.
    assert re.search(r'type\s*=\s*"bind"\s*source\s*=\s*"\$\{BASCULE_SOURCE_CONFD\}"\s*target\s*=\s*"/config"\s*readonly\s*=\s*true', job)
    assert re.search(r'type\s*=\s*"volume"\s*source\s*=\s*"\$\{BASCULE_VOLUME_DATA\}"\s*target\s*=\s*"/data"\s*readonly\s*=\s*false', job)
    # « volumes = [...] » ferait un bind relatif qui crée une base vide sans rien dire (bug Graphiti corrigé, PR #707).
    assert not re.search(r"(?m)^\s*volumes\s*=", job)


def test_variables_mortes_degagees_et_secret_hors_git():
    """GATUS_TOKEN (seule variable lue) arrive par la variable Nomad ; les restes morts NTFY_URL/NTFY_BASIC/PORT sont dégagés."""
    job = _lire(JOB)
    # Le jeton n'est jamais écrit en clair : il vient du gabarit qui lit la variable Nomad.
    assert re.search(r'GATUS_TOKEN=\{\{ \.GATUS_TOKEN \}\}', job)
    assert not re.search(r'GATUS_TOKEN\s*=\s*"', job), "jeton jamais en dur"
    # Non secrets, dans le bloc env.
    assert re.search(r'(?m)^\s*GATUS_CONFIG_PATH = "/config"$', job)
    assert re.search(r'(?m)^\s*GATUS_LOG_LEVEL   = "INFO"$', job)
    # Restes morts de l'ancien montage à la main : la conf ne les lit nulle part (alerting via 127.0.0.1:9077). On vérifie
    # qu'ils ne sont ni posés en env ni lus dans la variable Nomad ; un commentaire peut encore les nommer pour l'expliquer.
    for mort in ("NTFY_URL", "NTFY_BASIC", "PORT"):
        assert not re.search(r"(?m)^\s*%s\s*=" % mort, job), "%s est inerte, il ne doit pas être posé en env" % mort
        assert "{{ .%s }}" % mort not in job, "%s ne doit pas être lu dans la variable Nomad" % mort


def test_rien_ne_demarre_avant_la_bascule():
    """Chaque source de montage et le jeton viennent de la variable nomad/jobs/gatus, lue par un gabarit qui l'attend."""
    job = _lire(JOB)
    gabarit = re.search(r'\{\{ with nomadVar "nomad/jobs/gatus" \}\}(.*?)\{\{ end \}\}', job, re.S).group(1)
    assert 'nomadVarExists "nomad/jobs/gatus"' not in job, "la tâche démarrerait à côté de l'ancien conteneur"
    clefs = set(re.findall(r"(BASCULE_\w+)=\{\{ \.\w+ \}\}", gabarit))
    assert clefs and clefs == set(re.findall(r"\$\{(BASCULE_\w+)\}", job))
    assert "GATUS_TOKEN={{ .GATUS_TOKEN }}" in gabarit, "le jeton aussi est retenu tant que la variable n'est pas posée"


def test_vps_et_sa_raison():
    job = _lire(JOB)
    assert re.search(r"(?m)^# vps : \S", job)
    assert re.search(r'# contrainte : [^\n]+\n\s*constraint \{\s*attribute = "\$\{node\.unique\.name\}"\s*value\s*= "vps"', job)


def test_pannes_connues_chacune_avec_son_ticket_officiel():
    lignes = [l for l in _lire("docs/erreurs_connues/gatus.md").splitlines() if re.match(r"\|\s*\d+\s*\|", l)]
    assert lignes
    ticket = re.compile(r"https://github\.com/(TwiN/gatus|hashicorp/nomad)/issues/\d+")
    assert [l[:60] for l in lignes if not ticket.search(l)] == []


def test_identity_et_passerelle_en_noop_car_gatus_n_appelle_aucun_modele():
    """Gatus ne lit jamais le jeton « passerelle » (aucun appel LLM) : identity et passerelle.env sont en
    change_mode = "noop". Sinon chaque reconnexion du client Nomad ré-émet le jeton, re-rend ces blocs et redémarre
    Gatus (issue #913), ce qui vide gatus_results_endpoint_success en mémoire et fait osciller ~19 modules.
    bascule.env (GATUS_TOKEN + sources de montage, contenu statique) reste « restart »."""
    job = _lire(JOB)
    identity = re.search(r"identity \{.*?\n      \}", job, re.S).group(0)
    assert 'name        = "passerelle"' in identity
    assert re.search(r'change_mode = "noop"', identity), "le bloc identity passerelle doit être noop"
    assert re.search(r'destination = "secrets/passerelle\.env"\s*\n\s*env\s*=\s*true\s*\n\s*change_mode = "noop"', job), \
        "passerelle.env doit être noop"
    # bascule.env (le seul template dont Gatus lit vraiment le contenu : GATUS_TOKEN + sources de montage) reste restart.
    assert re.search(r'destination = "secrets/bascule\.env"\s*\n\s*env\s*=\s*true\s*\n\s*change_mode = "restart"', job), \
        "bascule.env doit rester restart"
