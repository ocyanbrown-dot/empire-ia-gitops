"""268/601 restic — visibilité Prometheus par un fichier textfile node_exporter (FOCUS point 5).

Jusqu'ici la fraîcheur des sauvegardes ne passait QUE par le battement Gatus ; côté Prometheus
`{__name__=~".*restic.*"}` était VIDE (Ocyan « rien d'invisible »). La sentinelle (écrivain unique, déjà là, toutes
les 5 min) écrit EN PLACE un fichier textfile node_exporter — pré-créé par le rôle node_exporter, possédé par
l'utilisateur, 0644 (donc aucun sudo, jamais d'écriture dans le dossier root) — avec, pour les DEUX dépôts
(vps, portable) : restic_derniere_sauvegarde_timestamp{hote,depot} (epoch du dernier instantané confirmé, d'où
l'âge = time() - valeur) et restic_instantanes_total{hote,depot}.

Rouge sur main : ni le bloc textfile de la sentinelle, ni la pré-création du fichier par node_exporter, ni les
variables du rôle n'y existent. restic, curl et systemctl sont des faux sur le PATH ; date et python3 restent réels.
On réutilise le harnais de tests/test_restic_portable.py (VARS, _faux, _jouer, _rendre)."""
import os
import time

from conftest import RACINE
from test_restic_portable import SENTINELLE, _faux, _jouer, _rendre


def _valeur(contenu, prefixe):
    """Dernière valeur d'une ligne OpenMetrics 'prefixe} <valeur>' (0 si absente)."""
    for ligne in contenu.splitlines():
        if ligne.startswith(prefixe):
            return ligne.rsplit(None, 1)[-1]
    return None


def test_sentinelle_ecrit_le_textfile_pour_les_deux_depots(tmp_path, monkeypatch):
    """La sentinelle remplit le fichier textfile avec les 4 séries (2 dépôts x 2 métriques). Rouge sur main : le
    bloc d'écriture n'existe pas, le fichier reste vide."""
    binr, faux = _faux(tmp_path, mode="ok")
    # HOME vierge : pas de .cache/empire/restic-vps.etat, donc l'epoch VPS vient du repli systemd (récent).
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    (faux / "show").write_text(
        "Result=success\nExecMainStatus=0\nExecMainExitTimestamp=%s\n"
        % time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()), encoding="utf-8")

    etat_por = tmp_path / "por.etat"
    pepoch = int(time.time()) - 7200            # copie portable d'il y a 2 h
    etat_por.write_text(str(pepoch))
    nb_vps = tmp_path / "vps.nb"
    nb_vps.write_text("9\n")
    nb_por = tmp_path / "por.nb"
    nb_por.write_text("1\n")
    tf = tmp_path / "empire_restic.prom"
    tf.write_text("")                           # pré-créé, inscriptible (comme node_exporter le fait)

    texte = _rendre(SENTINELLE, restic_textfile=str(tf), restic_nb_vps=str(nb_vps),
                    restic_nb_portable=str(nb_por), restic_portable_etat=str(etat_por))
    r, _ = _jouer(tmp_path, texte, faux, "sentinelle.sh")
    assert r.returncode == 0, r.stdout + r.stderr

    contenu = tf.read_text()
    # Les 4 séries, pour les deux dépôts, étiquetées par l'hôte.
    vps_ts = 'restic_derniere_sauvegarde_timestamp{hote="empire-ia-tour",depot="vps"}'
    por_ts = 'restic_derniere_sauvegarde_timestamp{hote="empire-ia-tour",depot="portable"}'
    assert vps_ts in contenu, "série fraîcheur VPS absente du textfile :\n" + contenu
    assert por_ts in contenu, "série fraîcheur portable absente du textfile :\n" + contenu
    assert 'restic_instantanes_total{hote="empire-ia-tour",depot="vps"} 9' in contenu, contenu
    assert 'restic_instantanes_total{hote="empire-ia-tour",depot="portable"} 1' in contenu, contenu
    # La fraîcheur VPS est un epoch réel (> 0) : l'âge se lira côté Prometheus par time() - valeur.
    assert int(_valeur(contenu, vps_ts)) > 0, contenu
    assert int(_valeur(contenu, por_ts)) == pepoch, contenu
    # HELP/TYPE une seule fois (écrivain unique) : le fichier est un bloc OpenMetrics valide.
    assert contenu.count("# TYPE restic_derniere_sauvegarde_timestamp gauge") == 1, contenu
    assert contenu.count("# TYPE restic_instantanes_total gauge") == 1, contenu


def test_node_exporter_precree_le_fichier_restic():
    """Le fichier textfile est pré-créé par node_exporter, possédé par l'utilisateur (écriture EN PLACE par la
    sentinelle, sans sudo — le dossier reste à root). Rouge sur main : empire_restic.prom n'y est pas listé."""
    tasks = open(os.path.join(RACINE, "roles/node_exporter/tasks/main.yml"), encoding="utf-8").read()
    assert "empire_restic.prom" in tasks, \
        "node_exporter doit pré-créer empire_restic.prom (sinon la sentinelle ne peut pas l'écrire sans sudo)"


def test_defaults_declare_le_textfile_et_les_compteurs():
    """Le rôle déclare le chemin du textfile et les caches de nombre d'instantanés, pour les deux dépôts."""
    d = open(os.path.join(RACINE, "roles/restic_sauvegarde/defaults/main.yml"), encoding="utf-8").read()
    assert "restic_textfile:" in d, "defaults doit déclarer restic_textfile"
    assert "restic_nb_vps:" in d and "restic_nb_portable:" in d, "defaults doit déclarer les caches de compteurs"
