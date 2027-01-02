"""EliteBook (portable_linux, client Nomad dans WSL2, issue #237) : membre du cluster seulement branché au secteur.

WSL2 n'a ni démon udev ni événement ACPI, et ConditionACPower ne distingue pas les états sans relevé Linux : la règle
udev + ConditionACPower des portables bare-metal (classe « portable », PR #721) n'y marche pas. Un timer systemd
(empire-nomad-alimentation.timer) relit /sys/class/power_supply (repli interop Windows) et réconcilie l'éligibilité
(node drain -self -enable sur batterie, -disable sur secteur), idempotent. Ce drain ne touche QUE le client WSL
(nomad_wsl) : les portables FIXES (portable1-4) gardent leur drain par règle udev, inchangé.

Rouge sur main : ni le réconciliateur ni les unités n'existent, et RE_SOCLE ne les reconnaît pas."""
import os

from conftest import RACINE

SCRIPT = "roles/nomad/templates/empire-nomad-alimentation.sh.j2"
TACHES = "roles/nomad/tasks/main.yml"


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_unites_alimentation_du_socle(charger):
    regles = charger("ci/regles/regles.py")
    # Les deux unités de l'EliteBook sont reconnues du socle (un job Nomad ne peut pas se drainer lui-même).
    assert regles.RE_SOCLE.search("empire-nomad-alimentation.service")
    assert regles.RE_SOCLE.search("empire-nomad-alimentation.timer")
    # Non-régression : le drain des portables bare-metal reste du socle.
    assert regles.RE_SOCLE.search("empire-nomad-batterie.service")
    assert regles.RE_SOCLE.search("empire-nomad-secteur.service")
    # La barrière hors-Nomad passe : les deux unités sont couvertes par hors_nomad_exceptions.txt.
    assert regles.TESTS["hors_nomad_exception"](RACINE) == []


def test_reconciliateur_lit_alimentation_et_draine():
    s = _lire(SCRIPT)
    # Source canonique Linux de l'état, telle que demandée.
    assert "/sys/class/power_supply" in s
    # Repli pour WSL2 (qui n'expose pas power_supply) : interop Windows.
    assert "Win32_Battery" in s and "powershell.exe" in s
    # Les deux sens du drain, fonctions libres de Nomad.
    assert "node drain -self -enable" in s
    assert "node drain -self -disable" in s
    # Idempotent : lit l'état courant pour ne pas réarmer un drain déjà actif (sinon le délai repartirait sans fin).
    assert "Eligibility" in s and "Drain" in s


def test_script_inscrit_dans_pieces_depot():
    assert SCRIPT in _lire("ci/regles/pieces_depot.txt")


def test_gate_wsl_et_portables_fixes_intacts():
    t = _lire(TACHES)
    # Le réconciliateur, son service et son timer sont posés UNIQUEMENT sur le client WSL.
    assert "empire-nomad-alimentation.timer" in t
    assert "nomad_wsl | default(false) | bool" in t
    # Non-régression : le drain des portables bare-metal garde son gate sur la classe « portable ».
    assert "when: nomad_classe == 'portable'" in t
