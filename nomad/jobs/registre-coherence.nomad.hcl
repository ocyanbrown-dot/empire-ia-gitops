# 48 Registre des modules / catalogue de services : DÉCIDÉ au registre. Sonde de COHÉRENCE registre<->live, écrite par
# personne (Ocyan 24/12 « l'état live et réel = vérité pure »). Toutes les 15 min, ce job périodique lit le registre
# docs/SLO_MODULES.json (modules « décidé » non retirés) ET empire:module:niveau de Prometheus, calcule l'écart
# (modules oubliés + orphelins) et la fraîcheur, puis écrit le relevé dans le collecteur textfile de node_exporter de
# la tour (empire_registre.prom, créé par le job lui-même en root : le dossier node-exporter reste à root:root 755).
# NON DESTRUCTEUR (patron Trivy #114) : si le registre ou Prometheus est illisible, ou la réponse vide, le script sort
# sans rien écrire — le dernier bon relevé est gardé, jamais écrasé par une panne (la fraîcheur < 75 min gère
# l'obsolescence). python3 de la machine (bibliothèque standard seulement), aucun téléchargement.
#
# Sur la TOUR seulement (jumeau de registre-live) : elle tient le clone du réconciliateur (~/.cache/empire-ia-gitops-tour,
# branche valide = origin/main, la vérité DÉPLOYÉE), Prometheus local (9095) ET son node_exporter (dont le relevé reçoit
# le label machine="tour"). raw_exec en root (patron Trivy #114 / self-healing #109 : seul root écrit dans le dossier
# node-exporter root:root 755 ; le job crée et réécrit lui-même empire_registre.prom, et lit le clone du réconciliateur de
# godadmin que root lit sans peine). Pas de
# contrainte par attribut RAM (#736) : le job est épinglé à la tour par nécessité de données, jamais placé sur une petite
# machine, et reste minuscule (lecture d'un JSON + 1 requête HTTP).

job "registre-coherence" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    cron             = "*/15 * * * *"
    prohibit_overlap = true
  }

  # contrainte : la tour tient le checkout gitops + Prometheus + le node_exporter dont le relevé prend machine="tour".
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "g" {
    count = 1

    restart {
      attempts = 1
      interval = "1h"
      delay    = "5m"
      mode     = "fail"
    }

    task "releve" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      driver = "raw_exec"

      template {
        destination = "local/registre_coherence.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        import json, sys, time, urllib.request, urllib.parse
        # Clone du réconciliateur (branche valide = origin/main, la vérité DÉPLOYÉE), comme derive-nomad.nomad.hcl.
        # PAS ~/empire-ia-gitops : ce checkout sert à créer des worktrees (CLAUDE.md), il est sur une branche
        # quelconque, en retard et sale -> faux écart (orphelin) qui épinglait #48 en DEGRADE 4.0.
        REGISTRE = "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"
        PROM = "http://100.64.0.2:9095"
        SORTIE = sys.argv[1]
        try:
            mods = json.load(open(REGISTRE, encoding="utf-8"))["modules"]
            fiche = set(str(m["numero"]) for m in mods if m.get("decision") == "décidé" and "retire" not in m)
        except Exception:
            sys.exit(0)  # registre illisible : garder le dernier bon releve
        try:
            url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": "empire:module:niveau"})
            with urllib.request.urlopen(url, timeout=20) as r:
                res = json.load(r)["data"]["result"]
            live = set(s["metric"].get("numero") for s in res)
        except Exception:
            sys.exit(0)  # Prometheus illisible : garder le dernier bon releve
        if not fiche or not live:
            sys.exit(0)  # reponse vide (scrape rate) : garder le dernier bon releve, jamais faire croire a un ecart geant
        oublies = fiche - live
        orphelins = live - fiche
        ecart = len(oublies | orphelins)
        ts = int(time.time())
        lignes = [
            "# HELP empire_registre_rc Code du dernier calcul de coherence registre<->live (0 = registre et live lus).",
            "# TYPE empire_registre_rc gauge",
            "empire_registre_rc 0",
            "# HELP empire_registre_dernier_calcul_horodatage Heure du dernier calcul de coherence (secondes Unix).",
            "# TYPE empire_registre_dernier_calcul_horodatage gauge",
            "empire_registre_dernier_calcul_horodatage %d" % ts,
            "# HELP empire_registre_fiches_decidees Modules decides non retires du registre (docs/SLO_MODULES.json).",
            "# TYPE empire_registre_fiches_decidees gauge",
            "empire_registre_fiches_decidees %d" % len(fiche),
            "# HELP empire_registre_modules_live Modules connus en direct (empire:module:niveau de Prometheus).",
            "# TYPE empire_registre_modules_live gauge",
            "empire_registre_modules_live %d" % len(live),
            "# HELP empire_registre_ecart Modules oublies (registre, pas live) + orphelins (live, pas registre).",
            "# TYPE empire_registre_ecart gauge",
            "empire_registre_ecart %d" % ecart,
            "# HELP empire_registre_oublies Modules decides du registre absents du live (oublies).",
            "# TYPE empire_registre_oublies gauge",
            "empire_registre_oublies %d" % len(oublies),
            "# HELP empire_registre_orphelins Series de niveau en live sans fiche decidee au registre (orphelins).",
            "# TYPE empire_registre_orphelins gauge",
            "empire_registre_orphelins %d" % len(orphelins),
        ]
        # ecriture directe sur le .prom (cree par ce job en root) : le dossier root:root 755 interdit un .tmp d'un autre
        # uid, comme le releve-metriques de Trivy ; fichier ~1 Ko, lecture par le collecteur effectivement atomique.
        open(SORTIE, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
        EOT
      }

      config {
        command = "/usr/bin/python3"
        args    = ["${NOMAD_TASK_DIR}/registre_coherence.py",
                   "/var/lib/prometheus/node-exporter/empire_registre.prom"]
      }

      env {
        HOME = "/home/godadmin"
      }

      resources {
        cpu    = 100
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
