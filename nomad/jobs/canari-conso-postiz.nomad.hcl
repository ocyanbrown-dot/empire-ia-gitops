# Canari du consommateur ARGENT #175 Postiz (sonde de travail). Toutes les 30 min, sur la TOUR (raw_exec root : seul root
# ecrit dans le collecteur textfile de node_exporter /var/lib/prometheus/node-exporter). Interroge le service conso-postiz
# (decouverte Nomad « conso-postiz », jamais d'IP en dur) sur /canari et ecrit son verdict dans le collecteur textfile,
# lu par le Prometheus de la tour -> SLO conso-postiz-travail (slo/conso-postiz.yaml). NON DESTRUCTEUR (patron
# canari-embeddings #195 / Trivy #114) : ecrit toujours son releve ; la fraicheur (fenetre 2 h > cadence 30 min) gere
# l'obsolescence cote SLO ; le job ne tue rien, ne publie rien tout seul.
#
# Trois etats honnetes :
#   - service injoignable -> empire_conso_postiz_repond 0 (le module descend sous REPOND)
#   - service vivant mais cles absentes (gated) -> repond 1, cles_presentes 0, empire_conso_postiz_publication_ok ABSENT :
#     la preuve de travail reste ILLISIBLE (jamais fausse-verte), le module plafonne a REPOND (4)
#   - cles presentes -> empire_conso_postiz_publication_ok 1 (appel authentifie a l'API Postiz reussi) ou 0 (echec reel) :
#     le module monte seul a 4.5 -> 5, ou DEGRADE si l'appel echoue.
# AUCUN secret, AUCune cle ici : le canari ne parle qu'au service (qui, lui, detient les cles via OpenBao). Le releve
# ne contient que des 0/1 et un horodatage.
job "canari-conso-postiz" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["11,41 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    count = 1

    # contrainte : le node_exporter dont le releve prend machine="tour" est sur la tour ; jamais une petite machine.
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }
    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 10
    }

    task "canari" {
      driver = "raw_exec"

      # Adresse du service conso-postiz par le maillage (decouverte Nomad), jamais en dur. Chemin RELATIF en args
      # ("local/…") : un chemin absolu "/local/…" casse raw_exec (docs/erreurs_connues, bug raw_exec /local).
      template {
        destination = "local/addr_conso"
        change_mode = "noop"
        data        = <<-EOT
        {{ range nomadService "conso-postiz" }}http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      template {
        destination = "local/canari_conso_postiz.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/usr/bin/env python3
        # -*- coding: utf-8 -*-
        # Interroge le service conso-postiz /canari et ecrit le releve textfile de node_exporter. Toujours exit 0 :
        # les verdicts sont dans le textfile (patron canari-embeddings #195), jamais dans le code de sortie.
        import json, os, time, urllib.request
        SORTIE = "/var/lib/prometheus/node-exporter/empire_conso_postiz.prom"
        DELAI = 20

        def adresse():
            try:
                with open("local/addr_conso", encoding="utf-8") as f:
                    a = f.read().strip()
                return a.rstrip("/") if a else ""
            except OSError:
                return ""

        def sonder():
            base = adresse()
            if not base:
                print("CANARI_CONSO_POSTIZ : service conso-postiz introuvable (decouverte Nomad vide)")
                return {"repond": 0}
            try:
                rq = urllib.request.Request(base + "/canari", headers={"Accept": "application/json"})
                with urllib.request.urlopen(rq, timeout=DELAI) as r:
                    d = json.load(r)
                d["repond"] = 1
                return d
            except Exception as e:
                print("CANARI_CONSO_POSTIZ : service injoignable : %s %s" % (type(e).__name__, str(e)[:80]))
                return {"repond": 0}

        def ecrire(etat):
            repond = 1 if etat.get("repond") else 0
            lignes = [
                "# HELP empire_conso_postiz_repond Le service conso-postiz a repondu a /canari (1) ou non (0).",
                "# TYPE empire_conso_postiz_repond gauge",
                "empire_conso_postiz_repond %d" % repond,
            ]
            if repond:
                lignes += [
                    "# HELP empire_conso_postiz_coffre_ok Le service a lu secret/data/fournisseurs/postiz dans OpenBao (1) ou non (0).",
                    "# TYPE empire_conso_postiz_coffre_ok gauge",
                    "empire_conso_postiz_coffre_ok %d" % (1 if etat.get("coffre_ok") else 0),
                    "# HELP empire_conso_postiz_cles_presentes url + api_key presentes au coffre (1) ou non (0).",
                    "# TYPE empire_conso_postiz_cles_presentes gauge",
                    "empire_conso_postiz_cles_presentes %d" % (1 if etat.get("cles_presentes") else 0),
                ]
                # empire_conso_postiz_publication_ok n'est ecrit QUE si les cles sont la : sinon la serie est ABSENTE
                # et la preuve de travail reste ILLISIBLE (jamais fausse-verte, jamais fausse-rouge). C'est le gate honnete.
                if etat.get("cles_presentes"):
                    lignes += [
                        "# HELP empire_conso_postiz_publication_ok Appel authentifie a l'API Postiz (planifier/publier) reussi (1) ou echoue (0).",
                        "# TYPE empire_conso_postiz_publication_ok gauge",
                        "empire_conso_postiz_publication_ok %d" % (1 if etat.get("publication_ok") else 0),
                    ]
            lignes += [
                "# HELP empire_conso_postiz_horodatage Heure du dernier passage du canari conso-postiz (s Unix).",
                "# TYPE empire_conso_postiz_horodatage gauge",
                "empire_conso_postiz_horodatage %d" % int(time.time()),
            ]
            tmp = SORTIE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                for l in lignes:
                    print(l, file=f)
            os.replace(tmp, SORTIE)

        def main():
            etat = sonder()
            ecrire(etat)
            print("CANARI_CONSO_POSTIZ : repond=%d coffre_ok=%s cles=%s publication_ok=%s"
                  % (1 if etat.get("repond") else 0, etat.get("coffre_ok"), etat.get("cles_presentes"),
                     etat.get("publication_ok")))
            raise SystemExit(0)

        if __name__ == "__main__":
            main()
        EOT
      }

      config {
        command = "/usr/bin/python3"
        args    = ["local/canari_conso_postiz.py"]
      }

      resources {
        cpu    = 100
        memory = 64
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
