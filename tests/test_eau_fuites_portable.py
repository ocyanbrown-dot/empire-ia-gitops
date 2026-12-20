"""Eau (coordination 18/12 17:19Z) : du vrai travail récurrent tourne sur le portable, pas sur le VPS. Premier travail :
le TROU laissé par porte-sentinelle (docs/PIECES_MAISON.md), la recherche de secrets, faite par TruffleHog
(trufflesecurity/trufflehog, module officiel déjà au registre, Ocyan 16/12 « OUI ») sur l'historique du dépôt public
empire-ia-gitops, toutes les heures, en déploiement Prefect sur la file « portable » du pool « eau ». Le portable n'a
pas git : MinGit (git-for-windows, archive officielle) lui est posé à côté de TruffleHog."""
import json
import os

import jinja2
import yaml

from conftest import RACINE

FLUX = "roles/prefect_worker/files/fuites_depot.py"


def _yaml(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _ligne(verifie, detecteur="Github", fichier="a.yml", commit="0123456789abcdef", brut="ghp_SECRET"):
    return json.dumps({"DetectorName": detecteur, "Verified": verifie, "Raw": brut, "Redacted": "",
                       "SourceMetadata": {"Data": {"Git": {"file": fichier, "commit": commit, "line": 3}}}})


def test_commande_trufflehog_sur_l_historique_du_depot_public(charger):
    m = charger(FLUX)
    c = m.commande("trufflehog")
    assert c[:3] == ["trufflehog", "git", "https://github.com/ocyanbrown-dot/empire-ia-gitops.git"]
    for morceau in ("--json", "--no-update", "--results=verified,unknown"):
        assert morceau in c


def test_resultats_sans_aucune_valeur_de_secret(charger):
    m = charger(FLUX)
    texte = "\n".join([_ligne(True), "bruit non json", _ligne(False, "Slack", "b.md")])
    r = m.lire_resultats(texte)
    assert [x["verifie"] for x in r] == [True, False]
    assert r[0] == {"detecteur": "Github", "verifie": True, "fichier": "a.yml", "commit": "01234567", "ligne": 3}
    assert "ghp_SECRET" not in json.dumps(r)


def test_git_du_portable_mis_devant_dans_le_path(charger):
    m = charger(FLUX)
    env = m.environnement({"PATH": "C:\\Windows"}, "C:\\empire-ia\\outils\\mingit\\cmd")
    assert env["PATH"] == "C:\\empire-ia\\outils\\mingit\\cmd" + os.pathsep + "C:\\Windows"
    assert m.environnement({"PATH": "/usr/bin"}, None)["PATH"] == "/usr/bin"


def test_deploiement_toutes_les_heures_sur_la_file_portable(charger):
    m = charger(FLUX)
    assert m.INTERVALLE_S == 3600 and m.ENTREE == "fuites_depot.py:fuites_depot"
    a = m.analyser(["--deployer", "--pool", "eau", "--file", "portable", "--dossier", "C:\\x",
                    "--trufflehog", "C:\\t\\trufflehog.exe", "--git-dossier", "C:\\g\\cmd"])
    assert (a.pool, a.file, a.trufflehog, a.git_dossier) == ("eau", "portable", "C:\\t\\trufflehog.exe", "C:\\g\\cmd")
    assert m.variables_job(a) == {"env": {"EMPIRE_TRUFFLEHOG": "C:\\t\\trufflehog.exe",
                                          "EMPIRE_GIT_DOSSIER": "C:\\g\\cmd"}}


def test_portable_installe_trufflehog_et_mingit_officiels_et_deploie():
    d = _yaml("roles/portable_windows/defaults/main.yml")
    outils = _yaml("roles/outils_utilisateur/defaults/main.yml")
    linux = [o for o in outils["outils_binaires"] if o["nom"] == "trufflehog"][0]
    assert linux["version"] == "{{ trufflehog_version }}"
    assert d["trufflehog_version_portable"] == outils["trufflehog_version"]  # même TruffleHog que le VPS et la tour
    url = jinja2.Template(d["trufflehog_portable_archive"]).render(**d)
    assert url.startswith("https://github.com/trufflesecurity/trufflehog/releases/download/") and "windows_amd64" in url
    assert len(d["trufflehog_portable_sha256"]) == 64
    url_git = jinja2.Template(d["mingit_portable_archive"]).render(**d)
    assert url_git.startswith("https://github.com/git-for-windows/git/releases/download/") and "MinGit" in url_git
    assert len(d["mingit_portable_sha256"]) == 64
    # Fin de la bascule (19/12) : le scan de la file portable est déployé par la tour, code tiré du dépôt
    # (tests/test_portable_file_bascule.py) ; le portable Windows garde TruffleHog et MinGit pour fuites-depot-nomad.
    taches = _yaml("roles/prefect_worker/tasks/main.yml")
    assert any("fuites_depot.py" in json.dumps(t) and "--depot" in json.dumps(t) and "portable" in json.dumps(t)
               for t in taches), "déploiement du flux fuites-depot sur la file portable"
