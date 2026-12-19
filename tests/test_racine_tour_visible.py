"""Nomad par défaut ([R-18]) : le rôle nomad est root, appliqué sur la tour (serveur Nomad) par sa minuterie root. Son
bilan (etat/resume_gitops_racine_tour.txt, écrit sur la tour) n'arrivait jamais sur le VPS : la sonde Gatus racine-tour
était rouge sans cause lisible par le connecteur. Le premier play lancé par la tour le recopie sur le VPS avec ses
autres bilans, sans toucher group_vars (qui ferait rejouer tous les plays root)."""
import yaml

from conftest import RACINE


def test_bilan_racine_tour_recopie():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name", "").startswith("Bilan, délais et CPU du passage précédent lus")]
    assert lecture, "tâche de lecture des bilans de la tour absente"
    boucle = str(lecture[0].get("loop"))
    assert "resume_gitops_racine_tour.txt" in boucle and "/var/lib/empire-ia/resume_gitops_racine_tour.txt" in boucle


def test_minuterie_root_de_la_tour_lue_par_systemd():
    """18/12 22:41Z : le bilan root de la tour n'existe pas sur la tour (lecture « absent », passage code 0). La
    minuterie root est-elle posée, active, et son dernier passage a-t-il réussi ? systemd le dit sans root
    (systemctl show) : recopié sur le VPS dans etat/racine_tour_systemd.txt."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    texte = yaml.safe_dump(taches, allow_unicode=True)
    assert "systemctl" in texte and "empire-gitops-racine.timer" in texte and "empire-gitops-racine.service" in texte
    assert "racine_tour_systemd.txt" in texte
    lecture = [t for t in taches if "systemctl" in yaml.safe_dump(t, allow_unicode=True)]
    assert lecture and lecture[0].get("delegate_to") == "tour" and lecture[0].get("failed_when") is False


def test_nomad_lu_sur_le_serveur_et_sur_le_portable():
    """18/12 22:54Z : à 17:54 Nomad ne listait que tour et vps (portable absent) et aucun prefect-worker. Pour donner la
    cause vérifiée ([R-16]) : le passage de la tour lit le serveur Nomad (nœuds, job prefect-worker) et l'agent du
    portable (agent-info, tâche planifiée EmpireIA-Nomad, fin de son journal) et les recopie dans etat/nomad_lecture.txt.
    Un portable injoignable n'arrête pas le passage (ignore_unreachable)."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    texte = yaml.safe_dump(taches, allow_unicode=True)
    assert "nomad_lecture.txt" in texte
    serveur = [t for t in taches if "prefect-worker" in yaml.safe_dump(t, allow_unicode=True)
               and "nomad_serveur_adresse" in yaml.safe_dump(t, allow_unicode=True)]
    assert serveur and serveur[0].get("failed_when") is False
    assert "node status" in texte.replace("\n", " ") or "node, status" in texte.replace("\n", " ")
    portable = [t for t in taches if t.get("delegate_to") == "portable"]
    assert portable and all(t.get("ignore_unreachable") is True and t.get("failed_when") is False for t in portable)
    assert "agent-info" in texte and "EmpireIA-Nomad" in texte and "nomad.log" in texte
    gabarit = open(RACINE + "/roles/portable_windows/templates/nomad.hcl.j2", encoding="utf-8").read()
    assert "log_file" in gabarit and "nomad.log" in gabarit


def test_config_du_portable_validee_par_nomad():
    """18/12 18:40 ET : l'agent du portable sort en code 1 (tâche EmpireIA-Nomad, « Dernier résultat 1 ») sans écrire
    son journal : il s'arrête avant, à la lecture de sa config. La commande officielle nomad config validate dit
    pourquoi ; elle est lue à chaque passage avec l'agent."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    portable = [t for t in taches if t.get("delegate_to") == "portable"]
    assert portable and "config validate" in str(portable[0].get("ansible.windows.win_shell"))


def test_meta_des_noeuds_lue():
    """19/12 00:35Z : le job prefect-worker a 0 allocation voulue dans son groupe linux (tour) ; ses contraintes lisent
    meta.prefect_file. La meta de chaque nœud est lue (nomad node meta read) pour la cause vérifiée."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    serveur = [t for t in taches if t.get("name", "").startswith("Serveur Nomad lu")]
    assert serveur and "nomad node meta read" in str(serveur[0].get("ansible.builtin.shell"))


def test_services_courts_du_vps_lus():
    """[F-24] étape 3 : 7 à 8 % du VPS en services courts sans nom ; le journal de systemd (« Consumed … CPU time ») et
    docker stats les nomment, recopiés dans etat/vps_services_courts.txt."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name", "").startswith("Services courts du VPS et conteneurs Docker lus")]
    assert lecture and "Consumed" in str(lecture[0]) and "docker stats" in str(lecture[0])
    assert any("vps_services_courts.txt" in str(t) for t in taches)


def test_verdict_de_l_eau_lu_a_chaque_passage():
    """19/12 02:20Z : etat/garde_derive.txt (niveau de l'eau lu dans Prometheus, vérificateur indépendant) datait de
    18/12 16:44 ET : il n'était écrit que quand le rôle verite rejouait (rôles touchés seulement). L'objectif du jour
    [F-24] (l'eau EN SERVICE) ne peut pas être lu sans lui. Le premier play le réécrit à chaque passage, depuis une
    seule source : roles/verite/tasks/garde_derive.yml, importé aussi par gatus.yml."""
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    inclus = [t for t in taches if (t.get("ansible.builtin.include_role") or {}).get("name") == "verite"]
    assert inclus and inclus[0]["ansible.builtin.include_role"].get("tasks_from") == "garde_derive.yml"
    gatus = open(RACINE + "/roles/verite/tasks/gatus.yml", encoding="utf-8").read()
    assert "import_tasks: garde_derive.yml" in gatus and "garde_derive.txt.j2" not in gatus, "deux sources"
    propre = yaml.safe_load(open(RACINE + "/roles/verite/tasks/garde_derive.yml", encoding="utf-8"))
    assert any("garde_derive.txt" in str(t.get("ansible.builtin.template", {}).get("dest", "")) for t in propre)


def test_cibles_prometheus_et_files_prefect_lues():
    """19/12 : le portable n'avait aucune mesure dans Prometheus et une file du pool eau était rouge dans Prefect, sans
    cause lisible par le connecteur. garde_derive.yml lit la santé des cibles de Prometheus et les pools et files de
    Prefect dans leurs API officielles, écrites dans etat/garde_derive.txt à chaque passage."""
    taches = yaml.safe_load(open(RACINE + "/roles/verite/tasks/garde_derive.yml", encoding="utf-8"))
    urls = " ".join(str((t.get("ansible.builtin.uri") or {}).get("url", "")) for t in taches)
    assert "/api/v1/targets" in urls and "/work_pools/filter" in urls and "/work_pools/eau/queues/filter" in urls
    for t in taches:
        if "ansible.builtin.uri" in t:
            assert t.get("failed_when") is False and t["ansible.builtin.uri"].get("timeout"), t.get("name")


def test_series_cpu_du_portable_lues():
    """19/12 22:17 ET : cible windows du portable « up », mais aucune série portable de machine:cpu_travail:pourcent.
    garde_derive.yml lit les noms des séries windows_cpu* reçues, pour lire la cause au lieu de la supposer."""
    taches = yaml.safe_load(open(RACINE + "/roles/verite/tasks/garde_derive.yml", encoding="utf-8"))
    urls = " ".join(str((t.get("ansible.builtin.uri") or {}).get("url", "")) for t in taches)
    assert "windows_cpu" in urls and "__name__" in urls
