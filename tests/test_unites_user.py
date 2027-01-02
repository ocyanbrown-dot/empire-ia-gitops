"""Chantier visibilite-systemd : delais.py expose l'etat des unites systemd de l'utilisateur (systemctl --user) au
collecteur textfile de node_exporter, parce que le collecteur systemd de node_exporter ne lit que le bus SYSTEME et ne
voit donc pas restic-sauvegarde.timer, empire-gitops-tour.timer, etc. (scope user, ~/.config/systemd/user).

Rouge sur main : unites_user_metriques / unites_user_lire n'existent pas encore dans delais.py (AttributeError).
Vert sur la tete : les metriques node_user_systemd_* sont produites.
"""
import importlib.util
import pathlib

DELAIS = pathlib.Path(__file__).resolve().parents[1] / "roles/ansible_pull/files/delais.py"
_spec = importlib.util.spec_from_file_location("delais_chantier", DELAIS)
delais = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(delais)


def test_metriques_unite_et_minuterie():
    texte = delais.unites_user_metriques(
        [{"unit": "restic-sauvegarde.timer", "active": "active"},
         {"unit": "restic-sauvegarde.service", "active": "inactive"},
         {"unit": "empire-gitops-tour.timer", "active": "active"}],
        {"restic-sauvegarde.timer": 1798854720})
    assert 'node_user_systemd_unit_state{name="restic-sauvegarde.timer",state="active",scope="user"} 1' in texte
    assert 'node_user_systemd_unit_state{name="restic-sauvegarde.service",state="inactive",scope="user"} 1' in texte
    assert 'node_user_systemd_timer_last_trigger_seconds{name="restic-sauvegarde.timer",scope="user"} 1798854720' in texte
    assert "# TYPE node_user_systemd_unit_state gauge" in texte
    assert "# TYPE node_user_systemd_timer_last_trigger_seconds gauge" in texte


def test_lecture_systemctl_injoignable_sans_exception():
    # Pas de session user (systemctl --user echoue) : aucune serie, jamais d'exception.
    assert delais.unites_user_lire(lambda args: (_ for _ in ()).throw(OSError())) == ([], {})


def test_lecture_parse_json_et_dernier_declenchement():
    def faux(args):
        if args[:1] == ["list-units"]:
            return '[{"unit":"a.timer","active":"active"},{"unit":"b.service","active":"failed"}]'
        if args[0] == "show" and args[1] == "a.timer":
            return "@1798850000\n"
        return ""
    unites, declenche = delais.unites_user_lire(faux)
    assert len(unites) == 2
    assert declenche == {"a.timer": 1798850000}  # .service ignore, jamais declenche absent


def test_unites_user_ne_leve_jamais(tmp_path, monkeypatch):
    # Si la lecture echoue (systemctl --user injoignable), unites_user() ne leve pas : la mesure des delais continue.
    monkeypatch.setattr(delais, "ETAT", str(tmp_path))
    delais.unites_user(lambda: (_ for _ in ()).throw(OSError()))
