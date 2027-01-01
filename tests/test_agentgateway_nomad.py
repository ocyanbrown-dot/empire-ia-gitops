"""Module 169 passerelle agentgateway (porte LLM unique du VPS devant GLM) en job Nomad, NOMAD_PARTOUT
(Ocyan 20/12 : « TOUT doit être un job nomad »). Remplace le service systemd --user agentgateway.service (rôle
bascule_glm, ADR 0009). Job DORMANT par count = 0 : aucune allocation désirée, donc aucune alloc « queued » que le SLO
nomad-placement compterait, aucun port disputé ; le service systemd sert toujours la porte ; la bascule passe count = 1
(commit revu) après coupure, témoignée, avec retour prêt. On vérifie aussi qu'aucune contrainte meta ne réintroduit la
salissure du SLO."""
import os
import re

from conftest import RACINE


def job():
    with open(os.path.join(RACINE, "nomad", "jobs", "agentgateway.nomad.hcl"), encoding="utf-8") as f:
        return f.read()


def test_image_figee_par_empreinte_et_vue_par_renovate():
    t = job()
    assert re.search(r"# renovate: datasource=docker depName=ghcr\.io/agentgateway/agentgateway\n"
                     r'\s*agentgateway_image = "v[0-9.]+@sha256:[0-9a-f]{64}"', t)
    assert re.search(r'driver\s*=\s*"docker"', t)
    assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true\s*$", t)


def test_vps_seulement():
    t = job()
    assert re.search(r'attribute = "\$\{node\.unique\.name\}"\s*value\s*=\s*"vps"', t)


def test_dormant_par_count_zero():
    """DORMANT par count = 0 : aucune allocation désirée, donc aucune alloc « queued » que le SLO nomad-placement
    (slo/nomad.yaml) compterait 24 h/24. La bascule passe count = 1 par un commit revu ; réveil épinglé au VPS par la
    contrainte node.unique.name (attribut, pas meta). On vérifie AUSSI qu'aucune contrainte sur un meta ne revient
    (elle laisserait une éval bloquée permanente, donc une « queued » perpétuelle, ce qui a motivé ce correctif).
    C'est ce qui rend sûr l'ajout du fichier dans nomad/jobs (soumis seul toutes les 30 min). Rouge sur main : count = 1
    et contrainte meta présentes."""
    t = job()
    assert re.search(r"(?m)^\s*count\s*=\s*0\s*(#.*)?$", t)
    assert "meta.agentgateway_nomad" not in t


def test_memes_adresses_que_le_service_systemd():
    t = job()
    for p in ("5798", "15000", "15020", "15021"):
        assert re.search(r"static\s*=\s*" + p + r"\b", t), p
    assert re.search(r'args\s*=\s*\["-f", "/local/config_prod\.yaml"\]', t)


def test_config_par_variable_nomad_jamais_de_secret_dans_git():
    t = job()
    assert 'nomadVar "nomad/jobs/agentgateway"' in t
    assert ".config_yaml" in t
    # Le job ne porte aucun secret : ni clé API amont, ni clé de session, ni clé Langfuse en clair.
    assert "apiKey" not in t
    assert not re.search(r"(?i)\b(sk|pk)-lf-[0-9a-f]", t)
    assert not re.search(r"(?m)^\s*session:\s*$", t)


def test_base_de_budgets_montee_zero_perte():
    """data.db (registre des budgets, ADR 0012) : montée depuis le dossier hôte existant, au MÊME chemin, jamais copiée
    ni effacée par le job."""
    t = job()
    assert "/home/godadmin/.local/share/agentgateway:/home/godadmin/.local/share/agentgateway" in t
    assert re.search(r'user\s*=\s*"1000:1000"', t)
