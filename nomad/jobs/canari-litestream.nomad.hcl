# vps : le canari restaure les répliques des bases SQLite du VPS (ottoo.db, data.db d'agentgateway) ; litestream et
#        la clé SFTP vers la tour (10.77.0.5) sont sur le VPS, et Gatus écoute en local 127.0.0.1:8090. Il tourne là.
#
# Module 269, sonde de travail cadencée. Toutes les 6 h (heure de Toronto) et pour chacune des deux bases :
#   1. `litestream restore -integrity-check full` tire la réplique depuis la tour (SFTP) et passe un PRAGMA
#      integrity_check complet sur la base restaurée (code 0 exigé) ; jusqu'à 3 essais bornés (un blip SFTP != panne) ;
#   2. la base restaurée n'est pas vide (page_count >= 1) ;
#   3. litestream est vivant : il a validé la chaîne LTX de cette base il y a moins de 2 h
#      (litestream_last_validation_success_timestamp_seconds, 127.0.0.1:9513/metrics ; validation toutes les 15 min) ;
#   4. la réplication AVANCE vraiment : aucune NOUVELLE erreur de sync depuis le dernier passage
#      (litestream_sync_error_count comparé à l'état gardé en local).
# Honnêteté (F-04) : la validation de litestream vérifie la COHÉRENCE de la chaîne LTX de la réplique (ordre, trous,
# chevauchements), PAS l'égalité réplique==source, et litestream ne publie aucune métrique d'âge. La sonde prouve donc :
# une réplique qui SE RESTAURE en base intègre + litestream vivant qui valide + 0 nouvelle erreur d'envoi. Elle ne
# chiffre pas un retard « < 10 s » (inmesurable de l'extérieur). success=true seulement si les 2 bases passent les 4 tests.
locals {
  curl_image = "curlimages/curl:8.11.1"
}

job "canari-litestream" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    crons            = ["17 */6 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "canari" {
    # contrainte : VPS seul (litestream ~/.local/bin, clé SFTP id_ed25519_tour, métriques 127.0.0.1:9513, Gatus local 127.0.0.1:8090).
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
      driver = "raw_exec"
      user   = "godadmin"
      lifecycle {
        hook    = "prestart"
        sidecar = false
      }
      config {
        command = "/bin/bash"
        args    = ["${NOMAD_TASK_DIR}/verifie.sh"]
      }
      env {
        HOME = "/home/godadmin"
      }
      template {
        destination = "local/litestream.yml"
        # 0644 : l'agent Nomad (root) rend le gabarit ; la tâche verifie tourne en godadmin et doit le lire.
        # Aucun secret en clair ici (chemins + clé d'hôte SSH publique seulement).
        perms       = "0644"
        change_mode = "noop"
        data        = <<-EOT
        dbs:
          - path: /home/godadmin/.hermes/scripts/ottoo/state/ottoo.db
            replica:
              type: sftp
              host: 10.77.0.5:22
              user: godadmin
              key-path: /home/godadmin/.ssh/id_ed25519_tour
              host-key: "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyNTYAAABBBA7OdAaZTBGw4DkD3aQ57Wur/HMa2i0S/RJbSZMiFjP244NtwHtcvCl7Dti4nIKCrS2/3niWcQQNhIklpF83/l8="
              path: /home/godadmin/litestream-replicas/ottoo
          - path: /home/godadmin/.local/share/agentgateway/data.db
            replica:
              type: sftp
              host: 10.77.0.5:22
              user: godadmin
              key-path: /home/godadmin/.ssh/id_ed25519_tour
              host-key: "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTYAAAAIbmlzdHAyNTYAAABBBA7OdAaZTBGw4DkD3aQ57Wur/HMa2i0S/RJbSZMiFjP244NtwHtcvCl7Dti4nIKCrS2/3niWcQQNhIklpF83/l8="
              path: /home/godadmin/litestream-replicas/agentgateway
        EOT
      }
      template {
        destination = "local/verifie.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        LS=/home/godadmin/.local/bin/litestream
        CFG="$NOMAD_TASK_DIR/litestream.yml"
        MET="http://127.0.0.1:9513/metrics"
        STATE=/home/godadmin/.local/state/litestream-canari
        mkdir -p "$STATE"
        now=$(date +%s)
        fail=""
        detail=""

        # Metriques (replique) : jusqu'a 2 essais, le job replique peut etre en train de redemarrer.
        metrics=""
        for i in 1 2; do
          metrics=$(curl -fsS --max-time 8 "$MET" 2>/dev/null) && [ -n "$metrics" ] && break
          sleep 10
        done

        # mval METRIQUE SRC [LEVEL] -> plus grande valeur entiere (ou vide)
        mval() {
          printf '%s\n' "$metrics" | awk -v m="$1{" -v d="db=\"$2\"" -v lv="$3" '
            index($1,m)==1 && index($0,d) && (lv=="" || index($0,"level=\"" lv "\"")) {printf "%d\n",$2}' \
            | sort -n | tail -1
        }

        verif() {
          nom="$1"; src="$2"
          out="$NOMAD_TASK_DIR/verif_$nom.db"
          rm -f "$out" "$out-wal" "$out-shm" "$out-journal"
          # 1) restauration + integrity full, bornee dans le temps, jusqu'a 3 essais (blip SFTP transitoire != panne)
          rc=1; rlog=""
          for i in 1 2 3; do
            rlog=$(timeout 150 "$LS" restore -config "$CFG" -integrity-check full -o "$out" "$src" 2>&1); rc=$?
            [ "$rc" -eq 0 ] && break
            rm -f "$out" "$out-wal" "$out-shm" "$out-journal"; sleep 15
          done
          if [ "$rc" -ne 0 ]; then
            fail="$fail restore-$nom-rc$rc"
            detail="$detail [$nom restore: $(printf '%s' "$rlog" | tail -1)]"
            return
          fi
          # 2) base restauree non vide
          pc=$(python3 -c "import sqlite3,sys;print(sqlite3.connect(sys.argv[1]).execute('PRAGMA page_count').fetchone()[0])" "$out" 2>/dev/null || echo 0)
          if [ "$pc" -lt 1 ] 2>/dev/null; then fail="$fail vide-$nom"; return; fi
          # 3) litestream vivant : validation LTX recente (< 2 h ; validation toutes les 15 min)
          ts=$(mval litestream_last_validation_success_timestamp_seconds "$src" 0)
          [ -z "$ts" ] && ts=$(mval litestream_last_validation_success_timestamp_seconds "$src" "")
          if [ -z "$ts" ]; then fail="$fail validation-absente-$nom"; return; fi
          age=$(( now - ts ))
          if [ "$age" -ge 7200 ]; then fail="$fail validation-vieille-$nom"; return; fi
          # 4) la replication AVANCE : aucune nouvelle erreur de sync depuis le dernier passage (etat garde en local)
          serr=$(mval litestream_sync_error_count "$src" "")
          [ -z "$serr" ] && serr=0
          sf="$STATE/$nom.syncerr"
          prev=$(cat "$sf" 2>/dev/null || echo -1)
          case "$prev" in ''|*[!0-9-]*) prev=-1 ;; esac
          echo "$serr" > "$sf"
          if [ "$prev" -ge 0 ] && [ "$serr" -gt "$prev" ]; then
            fail="$fail sync-erreurs-$nom-$prev-a-$serr"; return
          fi
          rm -f "$out" "$out-wal" "$out-shm" "$out-journal"
        }

        verif ottoo /home/godadmin/.hermes/scripts/ottoo/state/ottoo.db
        verif agentgateway /home/godadmin/.local/share/agentgateway/data.db

        if [ -z "$fail" ]; then
          echo "OK" > "$NOMAD_ALLOC_DIR/data/code"
          echo "CANARI_LITESTREAM_OK : ottoo.db et data.db se restaurent (integrity full), replique validee < 2 h, 0 nouvelle erreur de sync" > "$NOMAD_ALLOC_DIR/data/out"
        else
          echo "KO:$fail" > "$NOMAD_ALLOC_DIR/data/code"
          echo "CANARI_LITESTREAM_ECHEC :$fail$detail" > "$NOMAD_ALLOC_DIR/data/out"
        fi
        exit 0
        EOT
      }
      resources {
        cpu    = 25
        memory = 128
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
        cle="modules_litestream-restauration"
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
        GATUS_TOKEN={{ with nomadVar "nomad/jobs/canari-litestream" }}{{ .GATUS_TOKEN }}{{ end }}
        EOT
      }
      resources {
        cpu    = 12
        memory = 64
      }
    }
  }
}
