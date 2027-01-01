"""Module 54 — Registre CAPA + dérive : capa-couverture MESURE la couverture CAPA des sondes Gatus rouges. JUMEAU de
derive-reference (#48) : derive_reference joint les sélecteurs des preuves ↔ les séries live ; ce relevé joint les
SONDES GATUS rouges > 24 h ↔ les lignes de docs/CAPA.md. EN SERVICE = le mécanisme MESURE et ÉMET (décision #1067), pas
« couverture == 0 » : les fonctions pures (lignes_capa, classer, canari_ok, relever) sont exercées avec des entrées
synthétiques, aucun réseau, et le canari prouve la VRAIE logique métier (rouge sans CAPA -> non couverte).

Invariant rouge-vert : ROUGE sur la base (outils/derive_capa.py n'existe pas encore), VERT sur la tête. La logique vit
UNE seule fois dans outils/derive_capa.py (le job Nomad capa-couverture l'importe depuis le clone du réconciliateur ; ce
test l'importe tel quel — pas de copie, pas d'eval/exec, barrière Semgrep py-eval-exec-dynamique)."""
from conftest import RACINE

MODULE = "outils/derive_capa.py"
HCL = RACINE + "/nomad/jobs/capa-couverture.nomad.hcl"


def test_module_lit_le_clone_du_reconciliateur_pas_le_checkout_de_dev(charger):
    # Même invariant verrouillé que derive_reference : la vérité DÉPLOYÉE (clone origin/main), jamais le checkout de dev.
    mod = charger(MODULE)
    assert mod.CAPA == "/home/godadmin/.cache/empire-ia-gitops-tour/docs/CAPA.md"


def test_fenetre_24h_rouge_depuis(charger):
    # Une sonde n'est candidate qu'après 24 h de rouge continu (pas un soubresaut) : la fenêtre est nommée et non nulle.
    mod = charger(MODULE)
    assert mod.FENETRE == "24h" and mod.FENETRE_S == 86400


def test_lignes_capa_ne_lit_que_les_lignes_de_tableau_pas_la_prose(charger):
    mod = charger(MODULE)
    texte = (
        "# CAPA\n"
        "Une ligne peut relier une sonde avec un marqueur sonde:exemple-en-prose (prose, ignorée).\n"
        "| Date | Erreur | Classe | Garde de classe | PR |\n"
        "|---|---|---|---|---|\n"
        "| 2026-12-20 | panne X sonde:slo-nomad qui traîne | classe Y sonde:reel-01 | une_garde | #1 |\n"
        "| 2026-12-21 | panne sans marqueur de sonde | classe | autre_garde | #2 |\n"
    )
    # Deux marqueurs dans la ligne de tableau ; le marqueur de prose (exemple-en-prose) est ignoré.
    assert mod.lignes_capa(texte) == {"slo-nomad", "reel-01"}


def test_classer_rouge_avec_capa_couverte_sans_capa_non_couverte_attendu_exclu(charger):
    mod = charger(MODULE)
    rouges = {"slo-nomad", "reel-01", "preuve-canari"}
    attendu = {"preuve-canari"}          # rouge par design : exclu du décompte
    capa_couvre = {"slo-nomad"}          # une ligne CAPA cite slo-nomad
    couvertes, non_couvertes = mod.classer(rouges, attendu, capa_couvre)
    assert couvertes == ["slo-nomad"]              # rouge + CAPA = couverte
    assert non_couvertes == ["reel-01"]            # rouge sans CAPA = non couverte (dérive non documentée)
    # preuve-canari (attendu) n'est nulle part ; une sonde verte n'est jamais dans « rouges » donc jamais classée.
    assert "preuve-canari" not in couvertes and "preuve-canari" not in non_couvertes
    assert mod.classer(set(), attendu, capa_couvre) == ([], [])   # aucune rouge = aucune classée (verte ignorée)


def test_canari_classe_juste_le_scenario_temoin(charger):
    mod = charger(MODULE)
    # Mécanisme sain : rend 1, même avec des vraies données non vides (qui ne contiennent pas les noms témoins).
    assert mod.canari_ok({"slo-nomad", "reel-01"}, mod.ATTENDU_ROUGE) == 1
    assert mod.canari_ok(set(), frozenset()) == 1


def test_canari_echoue_si_un_temoin_est_pollue(charger):
    mod = charger(MODULE)
    # Si le témoin « sans CAPA » se retrouve couvert par erreur, ou le témoin « avec CAPA » attendu, le canari tombe à 0
    # (le mécanisme ne peut plus prouver qu'il classe juste) : signal honnête, jamais un faux vert.
    assert mod.canari_ok({mod.TEMOIN_NON}, frozenset()) == 0          # TEMOIN_NON cité par une « ligne CAPA » -> couvert
    assert mod.canari_ok(set(), frozenset({mod.TEMOIN_OUI})) == 0     # TEMOIN_OUI déclaré attendu -> plus couvert


def test_relever_emet_les_series_et_le_detail_des_non_couvertes(charger):
    mod = charger(MODULE)
    statuts = {"reel-01": "production", "slo-nomad": "nomad"}
    lignes = "\n".join(mod.relever(statuts, {"slo-nomad", "reel-01"}, frozenset(), {"slo-nomad"}, 1700000000))
    assert "empire_capa_rc 0" in lignes
    assert "empire_capa_dernier_calcul_horodatage 1700000000" in lignes
    assert "empire_capa_couvertes 1" in lignes
    assert "empire_capa_non_couvertes 1" in lignes
    assert "empire_capa_canari 1" in lignes
    # Le backlog est VISIBLE au détail (sonde + groupe), jamais un simple compteur muet :
    assert 'empire_capa_non_couverte{sonde="reel-01",groupe="production"} 1' in lignes
    assert 'empire_capa_non_couverte{sonde="slo-nomad"' not in lignes   # couverte : pas dans le détail


def test_job_execute_le_module_sans_copie_ni_eval_exec():
    # Le job n'embarque pas la logique (pas de copie -> pas de dérive du détecteur sur lui-même) : il importe le module
    # canonique depuis le clone. Aucun eval/exec (barrière Semgrep py-eval-exec-dynamique).
    hcl = open(HCL, encoding="utf-8").read()
    assert "/home/godadmin/.cache/empire-ia-gitops-tour/outils" in hcl
    assert "import derive_capa" in hcl
    assert "derive_capa.main(" in hcl
    for builtin in ("eval", "exec"):
        assert builtin + "(" not in hcl, "le job ne doit contenir aucun " + builtin + "() dynamique"
