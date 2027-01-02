"""Horizon (registre 336) suit RSSHub quand Nomad le déplace, sans redémarrage du worker Prefect.

Panne du 01/01/2027 20:19Z : le worker de la tour a démarré pendant le déplacement de RSSHub et a gardé l'ancienne
adresse dans son environnement. Le gabarit secrets/rsshub.env du job prefect-worker est en change_mode noop : Nomad
réécrit le fichier, jamais l'environnement de la tâche (doc officielle du bloc template). Le flux lit donc le fichier."""
import os

from conftest import RACINE

FLUX = "roles/prefect_worker/files/horizon_veille.py"
MAINTENANT = 1797681600          # 2026-12-19T12:00:00Z
RSS = (b"<rss><channel><item><title>New LLM</title><link>https://x/1</link><guid>g1</guid>"
       b"<pubDate>Sat, 19 Dec 2026 11:30:00 GMT</pubDate></item></channel></rss>")
ANCIENNE = "http://100.64.0.2:1200"
NOUVELLE = "http://100.64.0.7:1200"


def _adresse_lue(charger, tmp_path, fichier, env):
    """Joue une passe et rend l'adresse vraiment demandée à RSSHub. fichier=None : secrets/rsshub.env absent."""
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    if fichier is not None:
        (secrets / "rsshub.env").write_text(fichier, encoding="utf-8")
    demandes = []

    def lecteur(url):
        demandes.append(url)
        return RSS

    charger(FLUX).executer(dict(env, GATUS_TOKEN="j", NOMAD_SECRETS_DIR=str(secrets)), dossier=str(tmp_path / "etat"),
                           lecteur=lecteur, pousser=lambda u, e: None, maintenant=MAINTENANT, routes=["/hackernews"])
    assert len(demandes) == 1
    return demandes[0][:-len("/hackernews")]


def test_rsshub_deplace_le_fichier_de_nomad_passe_avant_l_environnement_fige(charger, tmp_path):
    assert _adresse_lue(charger, tmp_path, "RSSHUB_URL=%s\n" % NOUVELLE, {"RSSHUB_URL": ANCIENNE}) == NOUVELLE


def test_deux_copies_pendant_un_deplacement_donnent_une_adresse_valide(charger, tmp_path):
    # Le gabarit colle les deux services sur une seule ligne quand deux copies sont annoncées en même temps.
    colle = "RSSHUB_URL=%sRSSHUB_URL=%s\n" % (ANCIENNE, NOUVELLE)
    assert _adresse_lue(charger, tmp_path, colle, {"RSSHUB_URL": "http://100.64.0.9:1"}) in (ANCIENNE, NOUVELLE)


def test_fichier_absent_l_environnement_sert(charger, tmp_path):
    assert _adresse_lue(charger, tmp_path, None, {"RSSHUB_URL": ANCIENNE}) == ANCIENNE


def test_fichier_vide_l_environnement_sert(charger, tmp_path):
    assert _adresse_lue(charger, tmp_path, "\n", {"RSSHUB_URL": ANCIENNE}) == ANCIENNE


def test_le_job_du_worker_pose_bien_ce_fichier():
    with open(os.path.join(RACINE, "nomad/jobs/prefect-worker.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    assert 'destination = "secrets/rsshub.env"' in job and 'nomadService "rsshub"' in job
