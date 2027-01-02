"""Panne connue #6 (erreurs_connues/restic_sauvegarde.md) : un verrou restic perime (proprietaire mort)
bloquait backup/forget 2 h puis forget-code-11 faisait echouer le cycle (268 rouge le 02/01). Le correctif
pose `restic unlock` (perimes seulement, non-fatal) AVANT le backup dans les deux scripts. Ce test est le
"test rouge qui la detecte" qui manquait (colonne etait "aucun")."""
import pathlib

RACINE = pathlib.Path(__file__).resolve().parents[1]
TPL = RACINE / "roles" / "restic_sauvegarde" / "templates"
SCRIPTS = ["restic-sauvegarde.sh.j2", "restic-copie-portable.sh.j2"]


def _lire(nom):
    return (TPL / nom).read_text(encoding="utf-8")


def test_unlock_precede_le_backup():
    for nom in SCRIPTS:
        s = _lire(nom)
        iu = s.find('unlock 2>/dev/null || true')
        ib = s.find('backup --retry-lock')
        assert iu >= 0, "%s : 'restic unlock' absent (panne connue #6 non couverte)" % nom
        assert ib >= 0, "%s : commande backup introuvable" % nom
        assert iu < ib, "%s : 'unlock' doit preceder le 'backup'" % nom


def test_unlock_non_fatal():
    for nom in SCRIPTS:
        s = _lire(nom)
        ligne = [l for l in s.splitlines() if 'unlock' in l and l.strip().startswith('"$R"')]
        assert ligne, "%s : ligne de commande unlock absente" % nom
        assert '|| true' in ligne[0], "%s : unlock doit etre non-fatal (|| true)" % nom
