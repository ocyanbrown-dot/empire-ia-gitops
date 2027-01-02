# vps : la sonde pilote l'API Prefect du serveur (mesh 100.64.0.2:4200) pour PROUVER la reprise zéro-perte, puis pousse
#        son battement à Gatus en local (127.0.0.1:8090), comme les autres canaris de barrière. Elle tourne sur le VPS ;
#        le flux canari-reprise, lui, s'exécute sur le worker de la tour (déploiement canari-reprise-tour, file « tour »).
#
# Module 271, sonde de travail (canari) cadencée. Toutes les 6 h (heure de Toronto) :
#   1. lance le flux canari-reprise (2 tâches) sans attendre (run_deployment timeout=0) ;
#   2. le flux fait sa 1re tâche etape-persistee (résultat PERSISTÉ) puis s'AUTO-SUSPEND (suspend_flow_run) : le sous-
#      processus du run sort, exactement comme une coupure Nomad en plein milieu ;
#   3. la sonde attend l'état Suspended, puis REPLANIFIE le MÊME run (resume_flow_run) ;
#   4. au redémarrage le flux re-tourne depuis le haut : etape-persistee DOIT revenir en « Cached » (résultat réutilisé,
#      PAS ré-exécuté, clé de cache = flow_run.id stable), puis etape-finale s'exécute et le flux finit COMPLETED.
# success=true seulement si, via POST /api/task_runs/filter sur ce run, une etape-persistee est « Cached » ET une
# etape-finale « Completed » ET le flux « Completed ». Preuve de bout en bout du zéro-perte (une tâche finie n'est jamais
# refaite après coupure), pas un « prefect version ». Sinon rouge tout de suite avec la raison.
locals {
  # renovate: datasource=docker depName=prefecthq/prefect
  prefect_image = "3.9.9-python3.12@sha256:cb6874b745d3c61b0bcfd6a1d65c6bf7bd1427aaceea203625ce5923ce8a61f8"
  curl_image    = "curlimages/curl:8.11.1"
}

job "canari-reprise-prefect" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["47 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : VPS seul (battement poussé à Gatus en local 127.0.0.1:8090, comme les autres canaris de barrière ; l'API Prefect est jointe par le mesh 100.64.0.2:4200, le flux s'exécute sur le worker de la tour).
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }
    restart {
      attempts = 0
      mode     = "fail"
    }
    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "verifie" {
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
      driver = "docker"
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      config {
        image        = "prefecthq/prefect:${local.prefect_image}"
        network_mode = "host"
        entrypoint   = ["python"]
        args         = ["/local/sonde.py"]
      }
      env {
        PREFECT_API_URL = "http://100.64.0.2:4200/api"
      }
      template {
        destination = "local/sonde.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        # Pilote l'API Prefect : lance canari-reprise, attend Suspended, replanifie le MÊME run, exige etape-persistee
        # « Cached » (résultat réutilisé, PAS refait) + etape-finale « Completed » + flux « Completed ». Écrit OK/KO
        # dans /alloc/data pour la tâche pousse. Sort toujours 0 pour que le battement parte.
        import os
        import anyio
        from prefect.deployments import run_deployment
        from prefect.client.orchestration import get_client
        from prefect.flow_runs import resume_flow_run
        from prefect.client.schemas.filters import FlowRunFilter, FlowRunFilterId

        DEP = "canari-reprise/canari-reprise-tour"
        ALLOC = os.environ.get("NOMAD_ALLOC_DIR", "/alloc")


        def ecrire(code, message):
            d = os.path.join(ALLOC, "data")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "code"), "w") as f:
                f.write(code + "\n")
            with open(os.path.join(d, "out"), "w") as f:
                f.write(message + "\n")
            print(message)


        async def attendre(c, fid, cibles, tours, pas=3):
            fr = None
            for _ in range(tours):
                fr = await c.read_flow_run(fid)
                nom = fr.state.name if fr.state else "?"
                if nom in cibles:
                    return fr, True
                if fr.state and fr.state.is_final():
                    return fr, False
                await anyio.sleep(pas)
            return fr, False


        async def etats_taches(c, fid):
            trs = await c.read_task_runs(
                flow_run_filter=FlowRunFilter(id=FlowRunFilterId(any_=[fid])))
            pers, fin = [], []
            for tr in trs:
                etat = tr.state.name if tr.state else "?"
                if tr.name and tr.name.startswith("etape-persistee"):
                    pers.append(etat)
                elif tr.name and tr.name.startswith("etape-finale"):
                    fin.append(etat)
            return pers, fin


        async def main():
            fr = await run_deployment(name=DEP, timeout=0)
            fid = fr.id
            async with get_client() as c:
                fr, ok = await attendre(c, fid, {"Suspended", "Paused"}, 80)
                if not ok:
                    etat = fr.state.name if (fr and fr.state) else "?"
                    ecrire("KO:pas-suspendu-etat-" + str(etat),
                           "CANARI_REPRISE_ECHEC : le flux n'a pas atteint Suspended (etat %s)" % etat)
                    return
                await resume_flow_run(fid)
                fr, _ = await attendre(c, fid, {"Completed"}, 100)
                flux_ok = bool(fr and fr.state and fr.state.name == "Completed")
                # L'état terminal du flux peut devancer, dans l'API, la propagation des états
                # de ses task runs : etape-finale (dernière tâche) se lit alors encore non
                # « Completed » juste après que le flux soit « Completed » → faux rouge
                # (cached=True finale=False flux=True). On RELIT donc les task runs jusqu'à voir
                # etape-persistee « Cached » ET etape-finale « Completed » (borné à ~60 s). Rien
                # n'est affaibli : les 3 preuves restent exigées ; on retire le seul décalage de lecture.
                pers, fin, cached, finie = [], [], False, False
                for _ in range(20):
                    pers, fin = await etats_taches(c, fid)
                    cached = any(s == "Cached" for s in pers)
                    finie = any(s == "Completed" for s in fin)
                    if (cached and finie) or not flux_ok:
                        break
                    await anyio.sleep(3)
                if cached and finie and flux_ok:
                    ecrire("OK",
                           "CANARI_REPRISE_OK : etape-persistee reprise en Cached (resultat reutilise, pas refait), "
                           "etape-finale Completed, flux Completed")
                else:
                    raison = "cached=%s finale=%s flux=%s" % (cached, finie, flux_ok)
                    ecrire("KO:reprise-non-prouvee-" + raison.replace(" ", "-"),
                           "CANARI_REPRISE_ECHEC : reprise zero-perte non prouvee (%s ; persistee=%s finale=%s)"
                           % (raison, pers, fin))


        try:
            anyio.run(main)
        except Exception as e:
            ecrire("KO:exception-" + type(e).__name__,
                   "CANARI_REPRISE_ECHEC : exception %s : %s" % (type(e).__name__, e))
        EOT
      }
      resources {
        cpu    = 100
        memory = 512
      }
    }

    task "pousse" {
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
      driver = "docker"
      config {
        image        = "${local.curl_image}"
        network_mode = "host"
        entrypoint   = ["/bin/sh"]
        args         = ["/local/pousse.sh"]
      }
      template {
        destination = "local/pousse.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        cle="modules_canari-reprise-prefect"
        code=$(cat /alloc/data/code 2>/dev/null || echo X)
        out=$(cat /alloc/data/out 2>/dev/null || echo "")
        pousse() {
          curl -fsS -o /dev/null -w 'gatus http=%%{http_code}\n' -X POST -H "Authorization: Bearer $GATUS_TOKEN" \
            "http://127.0.0.1:8090/api/v1/endpoints/$cle/external?$1" || echo "battement non envoye (HTTP non-2xx ou connexion)"
        }
        echo "$out"
        if [ "$code" = "OK" ]; then
          pousse "success=true"
        else
          raison=$(printf '%s' "$code" | sed 's/^KO://; s/[^A-Za-z0-9._-]/-/g')
          pousse "success=false&error=$raison"
        fi
        EOT
      }
      template {
        destination = "secrets/gatus.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-reprise-prefect" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 12
        memory = 64
      }
    }
  }
}
