"""Tests de la logique de décision du Rééquilibreur (roles/verite/files/reequilibreur.py).

Logique pure, hors ligne, sans Nomad ni réseau : prouve surtout que le module REFUSE de toucher ce qu'il ne doit
jamais toucher (TABOU, non-service, épinglé dur, volume/état local) et qu'il ne bouge rien quand le cluster est
équilibré — ET qu'il ne reste pas bloqué sur le seul nœud le plus chaud : il balaie les nœuds surchargés et ne vise
qu'un nœud d'accueil capable d'exécuter l'alloc (driver/bridge).
"""
import importlib.util
import os

_CHEMIN = os.path.join(os.path.dirname(__file__), "..", "roles", "verite", "files", "reequilibreur.py")
_spec = importlib.util.spec_from_file_location("reequilibreur", _CHEMIN)
reeq = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reeq)

DENY = ["claude-rc", "agentgateway", "traefik", "hermes", "glm", "porte-litellm"]


def test_allocations_demande_les_ressources():
    """Anti-régression : sans ?resources=true, /v1/allocations n'inclut pas AllocatedResources, donc chaque cpu
    vaudrait 0, la réservation de chaque nœud serait 0 et le module croirait le cluster toujours équilibré (no-op)."""
    import inspect
    assert "/v1/allocations?resources=true" in inspect.getsource(reeq.lire_etat_cluster)


def _service(jid, contraintes=None, volumes=False, **extra):
    j = {"id": jid, "type": "service", "contraintes": contraintes or [], "volumes": volumes}
    j.update(extra)   # etat_local / ephemere_collant / en_deploiement / count_incoherent / drivers / besoin_bridge
    return j


def _pin(valeur="tour", op="="):
    return [{"attribute": "${node.unique.name}", "operateur": op, "value": valeur}]


# ---------------- est_pin_dur : seule l'égalité mono-nœud épingle ----------------

def test_est_pin_dur_egalite():
    assert reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "=", "value": "tour"})
    assert reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "", "value": "tour"})   # défaut Nomad = `=`
    assert reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "==", "value": "tour"})


def test_est_pin_dur_refuse_anti_affinite_et_filtres():
    assert not reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "!=", "value": "portable"})
    assert not reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "regexp", "value": "portable.*"})
    assert not reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "distinct_hosts", "value": "true"})
    assert not reeq.est_pin_dur({"attribute": "${attr.nomad.service_discovery}", "operateur": "=", "value": "true"})
    assert not reeq.est_pin_dur({"attribute": "${node.unique.name}", "operateur": "=", "value": ""})  # valeur vide


# ---------------- est_deplacable : les gardes dures ----------------

def test_refuse_tabou_claude_rc():
    ok, raison = reeq.est_deplacable(_service("claude-rc"), {"id": "a1", "job_id": "claude-rc", "sain": True}, DENY)
    assert not ok and "TABOU" in raison


def test_refuse_tabou_agentgateway_et_traefik():
    for jid in ("agentgateway", "traefik", "hermes-pont", "porte-litellm"):
        ok, _ = reeq.est_deplacable(_service(jid), {"id": "a", "job_id": jid, "sain": True}, DENY)
        assert not ok, jid


def test_refuse_non_service():
    job = {"id": "canari-x", "type": "batch", "contraintes": [], "volumes": False}
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "canari-x", "sain": True}, DENY)
    assert not ok and "service" in raison


def test_refuse_epingle_dur_a_un_noeud():
    job = _service("rsshub", contraintes=_pin("tour"))
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "rsshub", "sain": True}, DENY)
    assert not ok and "unique.name" in raison


def test_accepte_anti_affinite_node_unique_name():
    # `!=` n'épingle pas à un nœud : l'alloc reste libre d'aller ailleurs -> déplaçable
    job = _service("web", contraintes=_pin("portable", op="!="))
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "web", "sain": True}, DENY)
    assert ok and raison == "déplaçable"


def test_refuse_volume():
    job = _service("langfuse", volumes=True)
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "langfuse", "sain": True}, DENY)
    assert not ok and "volume" in raison


def test_refuse_etat_local_bind_hote():
    # bind Docker à chemin hôte (ex /mnt/hdd/...) : données sur ce nœud, ne peut pas suivre -> refusé
    job = _service("stackstorm-ish", etat_local=True)
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "stackstorm-ish", "sain": True}, DENY)
    assert not ok and "état local" in raison


def test_refuse_alloc_non_saine():
    ok, raison = reeq.est_deplacable(_service("web"), {"id": "a", "job_id": "web", "sain": False}, DENY)
    assert not ok and "saine" in raison


def test_accepte_service_mobile_sans_volume_ni_pin():
    ok, raison = reeq.est_deplacable(_service("web"), {"id": "a", "job_id": "web", "sain": True}, DENY)
    assert ok and raison == "déplaçable"


def test_refuse_disque_ephemere_collant():
    job = _service("web", ephemere_collant=True)
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "web", "sain": True}, DENY)
    assert not ok and "collant" in raison


def test_refuse_deploiement_en_cours():
    job = _service("web", en_deploiement=True)
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "web", "sain": True}, DENY)
    assert not ok and "déploiement" in raison


def test_refuse_comptes_incoherents():
    job = _service("web", count_incoherent=True)
    ok, raison = reeq.est_deplacable(job, {"id": "a", "job_id": "web", "sain": True}, DENY)
    assert not ok and "incohérents" in raison


def test_refuse_alloc_trop_jeune():
    ok, raison = reeq.est_deplacable(_service("web"), {"id": "a", "job_id": "web", "sain": True, "cree_a": 700.0},
                                     DENY, maintenant=1000.0, min_age_s=900)
    assert not ok and "trop jeune" in raison


def test_accepte_alloc_assez_vieille():
    ok, raison = reeq.est_deplacable(_service("web"), {"id": "a", "job_id": "web", "sain": True, "cree_a": 1000.0},
                                     DENY, maintenant=3000.0, min_age_s=900)
    assert ok and raison == "déplaçable"


def test_min_age_desactive_par_defaut():
    ok, raison = reeq.est_deplacable(_service("web"), {"id": "a", "job_id": "web", "sain": True, "cree_a": 999.0}, DENY)
    assert ok and raison == "déplaçable"


# ---------------- noeud_faisable ----------------

def test_noeud_faisable_permissif_si_inconnu():
    # capacités inconnues (clés absentes) -> on n'exclut pas
    assert reeq.noeud_faisable({"id": "n"}, _service("web"))


def test_noeud_faisable_refuse_driver_manquant():
    noeud = {"id": "n", "drivers": {"raw_exec"}, "bridge": False}
    assert not reeq.noeud_faisable(noeud, _service("web", drivers={"docker"}))
    assert reeq.noeud_faisable(noeud, _service("autoscaler", drivers={"raw_exec"}))


def test_noeud_faisable_refuse_bridge_absent():
    noeud = {"id": "n", "drivers": {"docker"}, "bridge": False}
    assert not reeq.noeud_faisable(noeud, _service("web", drivers={"docker"}, besoin_bridge=True))
    noeud_ok = {"id": "m", "drivers": {"docker"}, "bridge": True}
    assert reeq.noeud_faisable(noeud_ok, _service("web", drivers={"docker"}, besoin_bridge=True))


# ---------------- _bind_a_etat_local : détection d'état docker ----------------

def test_bind_hote_absolu_est_etat_local():
    # bloc mount {} avec source hôte absolue (ex stackstorm /mnt/hdd) -> état local
    cfg = {"image": "mongo", "mount": [{"type": "bind", "source": "/mnt/hdd/stackstorm/data/mongo", "target": "/data/db"}]}
    assert reeq._bind_a_etat_local(cfg)


def test_volume_nomme_est_etat_local():
    # bloc mount {} type=volume (ex langfuse postgres) -> état local
    cfg = {"image": "postgres", "mount": [{"type": "volume", "source": "langfuse_pg_data", "target": "/var/lib/postgresql/data"}]}
    assert reeq._bind_a_etat_local(cfg)


def test_volumes_raccourci_hote_est_etat_local():
    assert reeq._bind_a_etat_local({"volumes": ["/mnt/hdd/x:/data"]})


def test_bind_relatif_alloc_nest_pas_etat_local():
    # montage-mpt : local/config.toml monté dans le conteneur -> recréé à chaque placement, aucun état
    assert not reeq._bind_a_etat_local({"volumes": ["local/config.toml:/app/config.toml"]})
    assert not reeq._bind_a_etat_local({"image": "x"})
    assert not reeq._bind_a_etat_local(None)


# ---------------- ecart_reservation ----------------

def test_ecart_calcule():
    noeuds = [
        {"id": "t", "nom": "tour", "reserve": 920, "total": 1000, "eligible": True, "statut": "ready"},
        {"id": "p", "nom": "portable", "reserve": 0, "total": 1000, "eligible": True, "statut": "ready"},
    ]
    assert abs(reeq.ecart_reservation(noeuds) - 92.0) < 0.01


def test_ecart_zero_si_un_seul_noeud_eligible():
    noeuds = [
        {"id": "t", "nom": "tour", "reserve": 920, "total": 1000, "eligible": True, "statut": "ready"},
        {"id": "p", "nom": "portable", "reserve": 0, "total": 1000, "eligible": False, "statut": "ready"},
    ]
    assert reeq.ecart_reservation(noeuds) == 0.0


# ---------------- choisir_deplacement ----------------

def _cluster(reserve_tour=9200, reserve_portable=0):
    noeuds = [
        {"id": "t", "nom": "tour", "reserve": reserve_tour, "total": 10000, "eligible": True, "statut": "ready"},
        {"id": "p", "nom": "portable", "reserve": reserve_portable, "total": 10000, "eligible": True, "statut": "ready"},
    ]
    return noeuds


def test_rien_si_equilibre():
    noeuds = _cluster(reserve_tour=5000, reserve_portable=4000)  # écart 10 < 25
    choix, raison = reeq.choisir_deplacement(noeuds, {}, {}, DENY)
    assert choix is None and "équilibré" in raison


def test_choisit_le_plus_gros_mobile_qui_rentre():
    noeuds = _cluster()  # tour 92%, portable 0% -> écart 92
    allocs = {"t": [
        {"id": "a-petit", "job_id": "web", "cpu": 300, "sain": True},
        {"id": "a-gros", "job_id": "api", "cpu": 2000, "sain": True},
    ]}
    jobs = {"web": _service("web"), "api": _service("api")}
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix and choix["alloc_id"] == "a-gros" and choix["vers"] == "portable" and choix["de"] == "tour"


def test_saute_tabou_et_volume_meme_si_plus_gros():
    noeuds = _cluster()
    allocs = {"t": [
        {"id": "a-rc", "job_id": "claude-rc", "cpu": 3600, "sain": True},   # TABOU, le plus gros
        {"id": "a-lf", "job_id": "langfuse", "cpu": 3000, "sain": True},     # volume
        {"id": "a-ok", "job_id": "web", "cpu": 500, "sain": True},           # seul vraiment mobile
    ]}
    jobs = {"claude-rc": _service("claude-rc"), "langfuse": _service("langfuse", volumes=True), "web": _service("web")}
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix and choix["alloc_id"] == "a-ok"


def test_saute_epingle_dur():
    noeuds = _cluster()
    allocs = {"t": [{"id": "a-pin", "job_id": "rsshub", "cpu": 2000, "sain": True}]}
    jobs = {"rsshub": _service("rsshub", contraintes=_pin("tour"))}
    choix, raison = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix is None and "rentre" in raison


def test_ne_bouge_pas_si_ca_surcharge_la_cible():
    # écart 30 > seuil 25 (on agirait), MAIS portable déjà à 65% ; marge 10% -> plafond 9000 ;
    # un alloc de 3000 (6500+3000=9500 > 9000) déborderait -> on ne bouge pas.
    noeuds = _cluster(reserve_tour=9500, reserve_portable=6500)
    allocs = {"t": [{"id": "a", "job_id": "web", "cpu": 3000, "sain": True}]}
    jobs = {"web": _service("web")}
    choix, raison = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix is None and "rentre" in raison


def test_respecte_le_refroidissement():
    noeuds = _cluster()
    allocs = {"t": [{"id": "a", "job_id": "web", "cpu": 500, "sain": True}]}
    jobs = {"web": _service("web")}
    cooldown = {"web": 1000.0}
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY,
                                        cooldown=cooldown, maintenant=1500.0, cooldown_s=3600)
    assert choix is None  # déplacé il y a 500 s, cooldown 3600 s


def test_refroidissement_expire():
    noeuds = _cluster()
    allocs = {"t": [{"id": "a", "job_id": "web", "cpu": 500, "sain": True}]}
    jobs = {"web": _service("web")}
    cooldown = {"web": 1000.0}
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY,
                                        cooldown=cooldown, maintenant=5000.0, cooldown_s=3600)
    assert choix and choix["alloc_id"] == "a"  # 4000 s écoulés > 3600


def test_choisir_saute_alloc_trop_jeune():
    noeuds = _cluster()
    allocs = {"t": [{"id": "a", "job_id": "web", "cpu": 500, "sain": True, "cree_a": 900.0}]}
    jobs = {"web": _service("web")}
    choix, raison = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY,
                                             maintenant=1000.0, min_age_s=900)
    assert choix is None and "rentre" in raison


def test_balaye_au_dela_du_plus_chaud():
    """RACINE du bug candidat_present=0 : le nœud le plus chaud n'a QUE des jobs non déplaçables (system), mais un
    autre nœud surchargé porte un service mobile -> le module ne doit PAS abandonner au premier nœud."""
    noeuds = [
        {"id": "chaud", "nom": "portable2", "reserve": 900, "total": 1000, "eligible": True, "statut": "ready"},  # 90%
        {"id": "moyen", "nom": "portable3", "reserve": 800, "total": 1000, "eligible": True, "statut": "ready"},  # 80%
        {"id": "froid", "nom": "portable4", "reserve": 100, "total": 1000, "eligible": True, "statut": "ready"},  # 10%
    ]
    allocs = {
        "chaud": [{"id": "sys", "job_id": "node-exporter", "cpu": 900, "sain": True}],  # system, non déplaçable
        "moyen": [{"id": "mob", "job_id": "exporteur", "cpu": 200, "sain": True}],       # service mobile
    }
    jobs = {
        "node-exporter": {"id": "node-exporter", "type": "system", "contraintes": [], "volumes": False},
        "exporteur": _service("exporteur"),
    }
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix and choix["alloc_id"] == "mob" and choix["de"] == "portable3" and choix["vers"] == "portable4"


def test_ne_vise_pas_un_noeud_daccueil_infaisable():
    """Bug cible infaisable : le nœud le plus libre ne sait PAS exécuter docker (raw_exec seul, sans bridge) ;
    un service docker ne doit pas le viser -> il vise le nœud faisable le moins chargé, sinon rien."""
    noeuds = [
        {"id": "t", "nom": "tour", "reserve": 9000, "total": 10000, "eligible": True, "statut": "ready",
         "drivers": {"docker", "exec", "raw_exec"}, "bridge": True},                      # 90%
        {"id": "pl", "nom": "portable_linux", "reserve": 4000, "total": 10000, "eligible": True, "statut": "ready",
         "drivers": {"docker", "exec", "raw_exec"}, "bridge": True},                      # 40% faisable
        {"id": "p", "nom": "portable", "reserve": 100, "total": 10000, "eligible": True, "statut": "ready",
         "drivers": {"raw_exec"}, "bridge": False},                                       # 1% mais PAS docker
    ]
    allocs = {"t": [{"id": "a", "job_id": "montage", "cpu": 3000, "sain": True}]}
    jobs = {"montage": _service("montage", drivers={"docker"}, besoin_bridge=True)}
    choix, _ = reeq.choisir_deplacement(noeuds, allocs, jobs, DENY)
    assert choix and choix["vers"] == "portable_linux"   # pas "portable" (infaisable)


# ---------------- compter_scotches (diagnostic déclouage) ----------------

def test_scotches_compte_docker_epingle_sur_noeud_chaud():
    noeuds = _cluster(reserve_tour=9000, reserve_portable=500)  # tour 90%, portable 5% -> tour surchargée
    allocs = {"t": [
        {"id": "a1", "job_id": "rsshub", "cpu": 250, "sain": True},        # docker sans état, épinglé = scotché
        {"id": "a2", "job_id": "langfuse", "cpu": 1000, "sain": True},     # épinglé MAIS volume -> pas scotché
    ]}
    jobs = {
        "rsshub": _service("rsshub", contraintes=_pin("tour"), drivers={"docker"}),
        "langfuse": _service("langfuse", contraintes=_pin("tour"), drivers={"docker"}, volumes=True),
    }
    n, liste = reeq.compter_scotches(noeuds, allocs, jobs, DENY)
    assert n == 1 and liste == [("rsshub", "tour")]


def test_scotches_exclut_raw_exec():
    # litestream (raw_exec) épinglé : FS hôte invisible de l'API -> on ne l'affirme pas stateless, donc pas compté
    noeuds = _cluster(reserve_tour=9000, reserve_portable=500)
    allocs = {"t": [{"id": "a", "job_id": "litestream", "cpu": 100, "sain": True}]}
    jobs = {"litestream": _service("litestream", contraintes=_pin("tour"), drivers={"raw_exec"})}
    n, liste = reeq.compter_scotches(noeuds, allocs, jobs, DENY)
    assert n == 0 and liste == []


def test_scotches_ignore_noeud_froid():
    noeuds = _cluster(reserve_tour=500, reserve_portable=500)  # équilibré : aucun nœud chaud
    allocs = {"t": [{"id": "a1", "job_id": "rsshub", "cpu": 250, "sain": True}]}
    jobs = {"rsshub": _service("rsshub", contraintes=_pin("tour"), drivers={"docker"})}
    n, liste = reeq.compter_scotches(noeuds, allocs, jobs, DENY)
    assert n == 0 and liste == []


# ---------------- ecrire_metriques (jauges lues par node_exporter) ----------------

def test_metriques_contiennent_les_jauges(tmp_path):
    p = tmp_path / "empire_reequilibreur.prom"
    candidat = {"job_id": "web", "de": "tour", "vers": "portable"}
    reeq.ecrire_metriques(str(p), 79.2, False, 0, candidat, spread_actif=1, scotches=3)
    txt = p.read_text()
    assert "empire_reequilibreur_ecart_pct 79.2" in txt
    assert "empire_reequilibreur_spread_actif 1" in txt
    assert "empire_reequilibreur_candidat_present 1" in txt
    assert "empire_reequilibreur_scotches 3" in txt
    assert 'empire_reequilibreur_candidat{job="web",de="tour",vers="portable"} 1' in txt


def test_metriques_spread_perdu_et_sans_candidat(tmp_path):
    p = tmp_path / "x.prom"
    reeq.ecrire_metriques(str(p), 0.0, False, 0, None, spread_actif=0)
    txt = p.read_text()
    assert "empire_reequilibreur_spread_actif 0" in txt
    assert "empire_reequilibreur_candidat_present 0" in txt
    assert "empire_reequilibreur_scotches 0" in txt
    assert "empire_reequilibreur_candidat{" not in txt  # pas de série étiquetée sans candidat


def test_metriques_chemin_vide_ne_fait_rien():
    reeq.ecrire_metriques("", 10.0, False, 0, None)  # ne doit pas lever
