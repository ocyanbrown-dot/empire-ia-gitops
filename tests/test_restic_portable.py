"""601 restic any-to-any — copie de la tour sur un PORTABLE, EN PLUS du dépôt VPS #268 (FOCUS point 6).

La copie portable est additive et DÉCOUPLÉE de la copie VPS : restic-copie-portable.sh est appelé en fin de
restic-sauvegarde.sh avec « || true », donc un portable hors ligne ne peut jamais faire échouer
restic-sauvegarde.service (268 reste intact). Le script portable ne crée JAMAIS le dépôt lui-même (la place du
portable est vérifiée par Ansible, tasks/portable.yml, avant tout init) : dépôt absent => battement rouge, aucun
backup, aucun init. La sentinelle pousse aussi le battement portable depuis l'état local. La cible est
paramétrable (restic_portable_cible) : any-to-any, la copie peut viser n'importe quel portable.

restic, curl et systemctl sont remplacés par des faux sur le PATH ; date et python3 restent réels.
Plusieurs cas échouent sur main (le script/les variables n'y existent pas) et passent avec le correctif."""
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import jinja2
import pytest

from conftest import RACINE

COPIE = "roles/restic_sauvegarde/templates/restic-copie-portable.sh.j2"
SAUVEGARDE = "roles/restic_sauvegarde/templates/restic-sauvegarde.sh.j2"
SENTINELLE = "roles/restic_sauvegarde/templates/restic-sentinelle.sh.j2"
DEFAULTS = "roles/restic_sauvegarde/defaults/main.yml"
PORTABLE_YML = "roles/restic_sauvegarde/tasks/portable.yml"

VARS = {
    "restic_bin": "restic",
    "restic_depot": "sftp:godadmin@100.64.0.1:/home/godadmin/sauvegardes/restic-tour",
    "restic_cache": "/tmp/essai-cache-restic",
    "restic_sftp_commande": "ssh -i /k -o BatchMode=yes godadmin@100.64.0.1 -s sftp",
    "restic_hote": "empire-ia-tour",
    "restic_exclusions": ["venv", ".venv", "__pycache__"],
    "restic_sources": ["/mnt/hdd/media-out", "/mnt/hdd/projects"],
    "restic_garder": {"daily": 7, "weekly": 4, "monthly": 6},
    "restic_jour_verification": 7,
    "restic_part_verifiee": "5%",
    "restic_gatus_url": "http://127.0.0.1:18090",
    "restic_gatus_groupe": "sauvegarde",
    "restic_gatus_nom": "sauvegarde-restic",
    "restic_unite_sauvegarde": "restic-sauvegarde.service",
    "restic_sentinelle_periode_min": 5,
    "restic_sentinelle_fenetre_h": 26,
    "restic_portable_active": True,
    "restic_portable_depot": "sftp:godadmin@100.64.0.4:/home/godadmin/sauvegardes/restic-tour",
    "restic_portable_sftp_commande": "ssh -i /k -o BatchMode=yes godadmin@100.64.0.4 -s sftp",
    "restic_portable_gatus_nom": "sauvegarde-restic-portable",
    "restic_portable_cible": "empire-ia-portable1",
    "restic_portable_etat": "/tmp/essai-restic-portable.etat",
    # #268/#601 « rien d'invisible » : vars lues par les blocs textfile (sentinelle) et .nb (scripts de sauvegarde).
    # Sans elles, StrictUndefined ferait échouer le rendu sur la tête ; l'écriture du textfile est prouvée à part
    # (tests/test_restic_textfile.py). restic_textfile pointe un dossier absent : inerte ici.
    "restic_textfile": "/tmp/essai-ne-pas-ecrire/empire_restic.prom",
    "restic_nb_vps": "/tmp/essai-restic-vps.nb",
    "restic_nb_portable": "/tmp/essai-restic-portable.nb",
    "ansible_facts": {"env": {"HOME": "/home/godadmin"}},
}

FAUX_RESTIC = """#!/bin/bash
echo "restic $*" >> "$FAUX/appels"
mode=$(cat "$FAUX/mode" 2>/dev/null || echo ok)
sub=
for a in "$@"; do
  case "$a" in cat|backup|forget|check|snapshots|init) sub=$a; break;; esac
done
case "$sub" in
  cat) [ "$mode" = absent ] && exit 10 || exit 0 ;;
  snapshots) printf '[{"time":"%s"}]\\n' "$(date -u +%Y-%m-%dT%H:%M:%S+00:00)" ;;
  *) : ;;
esac
exit 0
"""
FAUX_CURL = """#!/bin/bash
echo "curl $*" >> "$FAUX/appels"
"""
FAUX_SYSTEMCTL = """#!/bin/bash
cat "$FAUX/show"
"""


def _lire(nom):
    return open(os.path.join(RACINE, nom), encoding="utf-8").read()


def _rendre(nom, **extra):
    # trim_blocks=True comme Ansible : les boucles {% for %} avec continuation « \ » en dépendent.
    env = jinja2.Environment(undefined=jinja2.StrictUndefined, trim_blocks=True)
    env.filters["quote"] = lambda s: "'%s'" % str(s).replace("'", "'\\''")
    return env.from_string(_lire(nom)).render(**{**VARS, **extra})


def _faux(tmp_path, mode="ok"):
    if not shutil.which("bash") or not shutil.which("date"):
        pytest.skip("bash/date absents")
    binr = tmp_path / "bin"
    faux = tmp_path / "faux"
    binr.mkdir()
    faux.mkdir()
    for nom, t in (("restic", FAUX_RESTIC), ("curl", FAUX_CURL), ("systemctl", FAUX_SYSTEMCTL)):
        (binr / nom).write_text(t)
        (binr / nom).chmod(0o755)
    (faux / "mode").write_text(mode)
    return binr, faux


def _jouer(tmp_path, script_texte, faux, nom="s.sh"):
    script = tmp_path / nom
    script.write_text(script_texte, encoding="utf-8")
    script.chmod(0o755)
    # Comme le « validate: sh -n » du rôle au déploiement.
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0, "sh -n a échoué sur " + nom
    binr = tmp_path / "bin"
    e = dict(os.environ, PATH="%s:%s" % (binr, os.environ["PATH"]), FAUX=str(faux),
             GATUS_TOKEN="jeton-essai", RESTIC_PASSWORD="motdepasse-essai")
    r = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=e)
    appels = (faux / "appels").read_text() if (faux / "appels").exists() else ""
    return r, appels


def _horodatage(heures):
    return (datetime.now(timezone.utc) - timedelta(hours=heures)).strftime("%Y-%m-%d %H:%M:%S UTC")


# ---- le script de la copie portable -------------------------------------------------------------------------------

def test_copie_depot_absent_rouge_sans_init_ni_backup(tmp_path):
    """Dépôt portable absent (restic cat config -> 10) : battement ROUGE, AUCUN init (c'est Ansible, place vérifiée,
    qui crée le dépôt) et AUCUN backup. Protège le disque du portable : le script ne crée jamais le dépôt lui-même."""
    binr, faux = _faux(tmp_path, mode="absent")
    etat = tmp_path / "etat"
    texte = _rendre(COPIE, restic_bin=str(binr / "restic"), restic_portable_etat=str(etat))
    r, appels = _jouer(tmp_path, texte, faux, "copie.sh")
    assert "sauvegarde-restic-portable" in appels and "success=false" in appels
    assert "depot-portable-absent" in appels
    # Aucun appel restic « init » ni « backup » : le script ne crée jamais le dépôt (place vérifiée par Ansible).
    restic_calls = [l for l in appels.splitlines() if l.startswith("restic ")]
    assert not any(" init" in l for l in restic_calls), "le script NE DOIT PAS créer le dépôt (init) : " + appels
    assert not any(" backup " in l for l in restic_calls), "aucun backup quand le dépôt est absent : " + appels
    assert not etat.exists(), "l'état ne doit pas être mis à jour sur un échec"


def test_copie_succes_pousse_vrai_et_ecrit_etat(tmp_path):
    """Dépôt présent et copie réussie (instantané neuf) : battement VERT sur l'endpoint portable et l'état local
    reçoit l'epoch de l'instantané (lu ensuite par la sentinelle)."""
    binr, faux = _faux(tmp_path, mode="ok")
    etat = tmp_path / "etat"
    texte = _rendre(COPIE, restic_bin=str(binr / "restic"), restic_portable_etat=str(etat))
    r, appels = _jouer(tmp_path, texte, faux, "copie.sh")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "sauvegarde-restic-portable" in appels and "success=true" in appels
    assert "success=false" not in appels
    assert etat.exists() and etat.read_text().strip().isdigit(), "l'état doit contenir l'epoch de l'instantané"


def test_cible_portable_parametrable(tmp_path):
    """Any-to-any : changer la cible (donc restic_portable_depot) fait pointer la copie vers un autre portable."""
    texte = _rendre(COPIE, restic_bin="restic", restic_portable_etat="/x",
                    restic_portable_depot="sftp:godadmin@100.64.0.6:/home/godadmin/sauvegardes/restic-tour",
                    restic_portable_sftp_commande="ssh -i /k -o BatchMode=yes godadmin@100.64.0.6 -s sftp")
    assert "100.64.0.6" in texte and "100.64.0.4" not in texte


# ---- l'appel best-effort depuis le script de sauvegarde VPS (découplage de 268) ------------------------------------

def test_sauvegarde_appelle_copie_en_best_effort():
    """restic-sauvegarde.sh appelle bien la copie portable, et en best-effort (|| true) : échoue sur main (absent)."""
    texte = _rendre(SAUVEGARDE, restic_bin="restic")
    assert "restic-copie-portable.sh" in texte
    i = texte.find("restic-copie-portable.sh")
    assert "|| true" in texte[i:i + 120], "l'appel de la copie portable doit être gardé par « || true »"


def test_sauvegarde_reste_verte_si_copie_portable_echoue(tmp_path):
    """Comportement découplé : même si le script portable ÉCHOUE (exit 1), restic-sauvegarde.sh sort 0 (268 intact)
    et pousse quand même son propre battement VPS vert. Échoue sur main : la copie n'y est pas appelée."""
    binr, faux = _faux(tmp_path, mode="ok")
    home = tmp_path / "home"
    libexec = home / ".local/libexec/empire-ia"
    libexec.mkdir(parents=True)
    (libexec / "restic-copie-portable.sh").write_text(
        '#!/bin/sh\necho "portable-appele" >> "$FAUX/appels"\nexit 1\n')
    (libexec / "restic-copie-portable.sh").chmod(0o755)
    texte = _rendre(SAUVEGARDE, restic_bin=str(binr / "restic"),
                    ansible_facts={"env": {"HOME": str(home)}})
    r, appels = _jouer(tmp_path, texte, faux, "sauvegarde.sh")
    assert r.returncode == 0, "268 ne doit pas tomber quand la copie portable échoue : " + r.stdout + r.stderr
    assert "portable-appele" in appels, "la copie portable doit bien être appelée par restic-sauvegarde.sh"
    assert "success=true" in appels, "le battement VPS (sauvegarde-restic) doit rester vert"


# ---- la sentinelle pousse aussi le battement portable depuis l'état local ------------------------------------------

def _jouer_sentinelle(tmp_path, portable_age_h):
    binr, faux = _faux(tmp_path, mode="ok")
    (faux / "show").write_text(
        "Result=success\nExecMainStatus=0\nExecMainExitTimestamp=%s\n" % _horodatage(1), encoding="utf-8")
    etat = tmp_path / "etat"
    if portable_age_h is not None:
        import time
        etat.write_text(str(int(time.time()) - int(portable_age_h * 3600)))
    texte = _rendre(SENTINELLE, restic_portable_etat=str(etat))
    r, appels = _jouer(tmp_path, texte, faux, "sentinelle.sh")
    assert r.returncode == 0, r.stdout + r.stderr
    portables = [l for l in appels.splitlines() if "sauvegarde-restic-portable" in l]
    assert portables, "la sentinelle doit pousser le battement portable : " + appels
    return "\n".join(portables)


def test_sentinelle_portable_etat_frais_pousse_vrai(tmp_path):
    assert "success=true" in _jouer_sentinelle(tmp_path, portable_age_h=1)


def test_sentinelle_portable_jamais_copie_pousse_faux(tmp_path):
    # Aucun état => copie portable jamais confirmée => battement portable ROUGE (indépendant du battement VPS).
    assert "success=false" in _jouer_sentinelle(tmp_path, portable_age_h=None)


def test_sentinelle_portable_etat_trop_vieux_pousse_faux(tmp_path):
    # 30 h > fenêtre 26 h : la dernière copie portable est trop vieille => rouge.
    assert "success=false" in _jouer_sentinelle(tmp_path, portable_age_h=30)


# ---- garde-fous Ansible : place du portable avant tout init, cible paramétrable ------------------------------------

def test_defaut_cible_et_hote_derive_de_la_cible():
    """La cible par défaut est un portable et l'hôte du dépôt est DÉRIVÉ de la cible (any-to-any, une seule variable)."""
    d = _lire(DEFAULTS)
    assert "restic_portable_active: true" in d
    assert "restic_portable_cible: empire-ia-portable1" in d
    assert "hostvars[restic_portable_cible]" in d


def test_init_portable_garde_place_avant_creation():
    """tasks/portable.yml ne crée le dépôt que si la place du portable suffit (df mesuré + marge), jamais à l'aveugle."""
    t = _lire(PORTABLE_YML)
    assert "restic_portable_besoin" in t and "restic_portable_dispo" in t and "restic_marge_go" in t
    assert "--output=avail" in t, "la place libre du portable doit être mesurée par df"
    assert "<= (restic_portable_dispo | int)" in t, "l'init n'a lieu que si besoin + marge <= place libre"
    # et tout est non-fatal : un portable injoignable n'échoue pas le rôle (block/rescue).
    assert "rescue:" in t
