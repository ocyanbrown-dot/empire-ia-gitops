"""268 restic : la sentinelle dit vrai sur la copie VPS pendant que la copie portable (#601) tourne (#480, #1095).

Le 01/01 de 22:35Z à 23:25Z au moins, sauvegarde-restic était rouge alors que l'instantané VPS de 22:29Z avait réussi :
la copie portable tourne dans la même unité, et systemd laisse ExecMainExitTimestamp vide tant que l'unité tourne.
restic-sauvegarde.sh note donc son résultat VPS dans un fichier, que la sentinelle lit d'abord.
Les deux scripts sont joués avec le même HOME : un chemin différent entre les deux ferait échouer ces tests."""
import time

from test_restic_portable import SAUVEGARDE, SENTINELLE, _faux, _jouer, _rendre

ETAT = ".cache/empire/restic-vps.etat"
EN_COURS = "Result=success\nExecMainStatus=0\nExecMainExitTimestamp=\n"


def _preparer(tmp_path, monkeypatch, show=EN_COURS):
    binr, faux = _faux(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    (faux / "show").write_text(show, encoding="utf-8")
    return binr, faux, home


def _sauvegarder(tmp_path, binr, faux, home):
    texte = _rendre(SAUVEGARDE, restic_bin=str(binr / "restic"), ansible_facts={"env": {"HOME": str(home)}})
    r, _ = _jouer(tmp_path, texte, faux, "sauvegarde.sh")
    (faux / "appels").unlink()
    return r


def _battement_vps(tmp_path, faux):
    texte = _rendre(SENTINELLE, restic_portable_etat=str(tmp_path / "absent"))
    r, appels = _jouer(tmp_path, texte, faux, "sentinelle.sh")
    assert r.returncode == 0, r.stdout + r.stderr
    lignes = [l for l in appels.splitlines() if "sauvegarde-restic/external" in l]
    assert len(lignes) == 1, appels
    return lignes[0]


def test_copie_portable_en_cours_garde_le_battement_vps_vert(tmp_path, monkeypatch):
    binr, faux, home = _preparer(tmp_path, monkeypatch)
    assert _sauvegarder(tmp_path, binr, faux, home).returncode == 0
    assert "success=true" in _battement_vps(tmp_path, faux)


def test_echec_vps_reste_rouge_meme_si_l_unite_repart(tmp_path, monkeypatch):
    # Une unité relancée remet Result à success : l'échec précédent doit rester visible par le fichier (0).
    binr, faux, home = _preparer(tmp_path, monkeypatch)
    (binr / "restic").write_text('#!/bin/bash\necho "restic $*" >> "$FAUX/appels"\nexit 1\n')
    (home / ETAT).parent.mkdir(parents=True)
    (home / ETAT).write_text(str(int(time.time()) - 3600))
    assert _sauvegarder(tmp_path, binr, faux, home).returncode == 1
    assert (home / ETAT).read_text().strip() == "0"
    assert "success=false" in _battement_vps(tmp_path, faux)


def test_unite_tuee_ou_instantane_trop_vieux_reste_rouge(tmp_path, monkeypatch):
    _, faux, home = _preparer(tmp_path, monkeypatch)
    (home / ETAT).parent.mkdir(parents=True)
    (home / ETAT).write_text(str(int(time.time()) - 30 * 3600))
    assert "success=false" in _battement_vps(tmp_path, faux)
    (faux / "appels").unlink()
    (home / ETAT).write_text(str(int(time.time()) - 3600))
    (faux / "show").write_text(EN_COURS.replace("Result=success", "Result=signal"), encoding="utf-8")
    assert "success=false" in _battement_vps(tmp_path, faux)
