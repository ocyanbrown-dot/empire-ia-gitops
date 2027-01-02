"""Mécanisme de la route naturelle universelle (issue #1102, fiche 588) : ci/passerelle/injecter.py pose le bloc
passerelle dans chaque tâche Nomad À PARTIR D'UNE SEULE SOURCE (la tâche de référence session-commande), sans éditer
les jobs à la main. Rouge sur la base de la PR : le script n'existe pas encore (le chargement échoue), donc aucune des
garanties ci-dessous n'est prouvée. Vert sur la tête : le script existe et tient ses promesses.

Le garde universel reste tests/test_route_naturelle.py ; ici on prouve l'OUTIL qui l'amène au vert, comme l'exige la
règle « tout script ajouté a son test » ([F-16])."""
from conftest import RACINE

CHEMIN = "ci/passerelle/injecter.py"

# Les morceaux exacts que le garde universel (test_route_naturelle) exige de chaque tâche : le bloc de référence DOIT
# tous les porter, sinon l'injection ne rendrait jamais une tâche conforme.
ATTENDUS = (
    'name        = "passerelle"',
    'aud         = ["empire-passerelle"]',
    "env         = true",
    "file        = true",
    'OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}',
    'ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}',
    "OPENAI_BASE_URL={{ .openai_base_url }}",
    "ANTHROPIC_BASE_URL={{ .anthropic_base_url }}",
    'nomadVarExists "nomad/jobs"',
)

JOB_MINIMAL = 'job "x" {\n  group "g" {\n    task "t" {\n      driver = "raw_exec"\n    }\n  }\n}\n'


def test_bloc_reference_porte_jeton_et_variables(charger):
    """Le bloc extrait de session-commande contient tout ce que le garde universel réclame."""
    inj = charger(CHEMIN)
    bloc = inj.bloc_reference(RACINE)
    for attendu in ATTENDUS:
        assert attendu in bloc, attendu


def test_injection_rend_une_tache_conforme(charger):
    """Injecté dans une tâche nue, le bloc la rend conforme au garde universel."""
    inj = charger(CHEMIN)
    bloc = inj.bloc_reference(RACINE)
    texte, touches = inj.injecter_texte(JOB_MINIMAL, bloc, "x.nomad.hcl", set())
    assert touches == ["t"]
    for attendu in ATTENDUS:
        assert attendu in texte, attendu


def test_injection_idempotente(charger):
    """Une 2e passe ne duplique rien : le marqueur reste unique et le texte ne bouge plus."""
    inj = charger(CHEMIN)
    bloc = inj.bloc_reference(RACINE)
    une, _ = inj.injecter_texte(JOB_MINIMAL, bloc, "x.nomad.hcl", set())
    deux, touches2 = inj.injecter_texte(une, bloc, "x.nomad.hcl", set())
    assert touches2 == [] and deux == une and une.count(inj.MARQUEUR) == 1


def test_exclus_jamais_touches(charger):
    """Une tâche dans l'ensemble exclu (porte, différé) n'est jamais modifiée."""
    inj = charger(CHEMIN)
    bloc = inj.bloc_reference(RACINE)
    texte, touches = inj.injecter_texte(JOB_MINIMAL, bloc, "x.nomad.hcl", {"x.nomad.hcl:t"})
    assert touches == [] and inj.MARQUEUR not in texte and texte == JOB_MINIMAL
