# 195 embeddings nomic-embed-text : canari qui mesure UN VRAI VECTEUR SUR CHAQUE APPAREIL (Ocyan 28/12). /api/tags répond
# 200 même quand l'embedder est figé (prouvé en direct 28/12 : .4 et .6 figés, /api/embed en timeout) : ici on DEMANDE un
# embed réel et on vérifie qu'il revient 768 nombres. Pour chaque embedder ollama-embed (portable_linux + portable1-3, sur
# ${maillage_ip}:11435, API ollama /api/embed) ET pour la porte LiteLLM qui répartit (100.64.0.1:4001, API OpenAI
# /v1/embeddings). Relevé par appareil dans le collecteur textfile de node_exporter de la tour (empire_embeddings_canari_ok
# {appareil="…"}) : aucune dépendance Gatus, aucun secret. NON DESTRUCTEUR (patron osquery #112 / Trivy #114) : le job écrit
# toujours son verdict ; le collecteur garde le dernier relevé, la fraîcheur (< 40 min) gère l'obsolescence côté SLO.
#
# Sur la TOUR (raw_exec root : seul root écrit dans /var/lib/prometheus/node-exporter ; le relevé y prend machine="tour").
# La tour (hôte, pas un conteneur pont) joint les IP de maillage des autres nœuds et du VPS : aucun effet de hairpin.
# Minuscule : un embed court par appareil toutes les 15 min.

job "canari-embeddings" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # toutes les 15 min, minute décalée des :00/:30 encombrés ; la fiche exige « 1 vecteur par appareil, < 40 min ».
    cron             = "8,23,38,53 * * * *"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le node_exporter dont le relevé prend machine="tour" est sur la tour ; jamais une petite machine.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "canari" {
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
        destination = "local/canari_embeddings.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/usr/bin/env python3
        # Mesure un vrai vecteur de 768 nombres sur chaque embedder + la porte. Écrit un relevé par appareil.
        import json, time, urllib.request
        SORTIE = "/var/lib/prometheus/node-exporter/empire_embeddings_canari.prom"
        DIMS = 768
        # 45 s : la porte répartit (groupe embed-router) et peut écarter + reprendre sur un appareil figé (délai 10 s côté
        # porte). Un embed seul fait ~2,5 s, mais une reprise après un appareil figé prend un multiple du délai porte ; on
        # laisse large pour ne mesurer QUE l'indisponibilité réelle, pas une reprise en cours. Un embedder direct, lui,
        # répond en ~2,5 s ou pas du tout (figé) — les 45 s ne le rendent pas faux (un figé expire pareil).
        DELAI = 45
        # appareil -> (url, "ollama"|"openai"). Les embedders parlent ollama /api/embed ; la porte parle OpenAI /v1.
        CIBLES = [
            ("portable_linux", "http://100.64.0.3:11435/api/embed", "ollama"),
            ("portable1",      "http://100.64.0.4:11435/api/embed", "ollama"),
            ("portable2",      "http://100.64.0.5:11435/api/embed", "ollama"),
            ("portable3",      "http://100.64.0.6:11435/api/embed", "ollama"),
            ("porte",          "http://100.64.0.1:4001/v1/embeddings", "openai"),
        ]

        def vecteur(url, genre):
            corps = json.dumps({"model": "nomic-embed-text", "input": "canari embeddings 195"}).encode()
            rq = urllib.request.Request(url, data=corps, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(rq, timeout=DELAI) as r:
                d = json.load(r)
            if genre == "ollama":
                v = (d.get("embeddings") or [d.get("embedding")])[0]
            else:
                v = d["data"][0]["embedding"]
            return v if isinstance(v, list) else None

        lignes = ["# HELP empire_embeddings_canari_ok Canari embeddings (1 = vrai vecteur de 768 nombres rendu par cet appareil).",
                  "# TYPE empire_embeddings_canari_ok gauge"]
        ok_total = 0
        for nom, url, genre in CIBLES:
            ok = 0
            try:
                v = vecteur(url, genre)
                if v is not None and len(v) == DIMS:
                    ok = 1
            except Exception as e:
                print("ECHEC %s : %s %s" % (nom, type(e).__name__, str(e)[:80]))
            ok_total += ok
            lignes.append('empire_embeddings_canari_ok{appareil="%s"} %d' % (nom, ok))
            print("%s ok=%d" % (nom, ok))
        ts = int(time.time())
        lignes += ["# HELP empire_embeddings_canari_horodatage Heure du dernier passage du canari embeddings (s Unix).",
                   "# TYPE empire_embeddings_canari_horodatage gauge",
                   "empire_embeddings_canari_horodatage %d" % ts]
        tmp = SORTIE + ".tmp"
        with open(tmp, "w") as f:
            f.write("\n".join(lignes) + "\n")
        import os
        os.replace(tmp, SORTIE)
        # 4 appareils embedders + la porte = 5 cibles ; au moins la porte + 1 appareil doivent rendre un vecteur.
        print("CANARI_EMBEDDINGS : %d/5 cibles ont rendu un vecteur de 768" % ok_total)
        raise SystemExit(0 if ok_total >= 2 else 1)
        EOT
      }

      config {
        command = "/usr/bin/python3"
        args    = ["local/canari_embeddings.py"]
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
