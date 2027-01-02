# Actionneur indépendant du cerveau (MAPE-K Execute), module « veilleur d'unités » — la VRAIE horloge du moteur de
# remédiation. Le moteur est déjà bâti et PROUVÉ dans le pack StackStorm empire (règle empire.remediation -> action
# remedier_unite, reset-failed+restart d'une unité systemd --user du VPS via une COMMANDE FORCÉE côté VPS
# ~/empire-ia/vole/st2/remedier_unite.sh : 1717 exécutions « succeeded » du 17 au 23/12). Son SEUL déclencheur était
# Hermès (le cerveau) qui publiait des gestes sur le bus NATS empire.gestes.> ; Hermès dormant -> moteur dormant depuis
# le 23/12. Le scanner VPS ~/empire-ia/vole/remediation_runbooks.py (qui lit systemctl --user --failed et POSTe chaque
# unité au webhook) existe aussi, mais sa minuterie remediation-runbooks.timer A DISPARU (0 timer live). Le TROU = un
# déclencheur indépendant du cerveau. Ce job l'apporte, SANS rien de maison côté exécution : il réutilise le webhook
# empire.remediation prouvé (exactement le contrat du scanner VPS : {unite, cause}).
#
# Pourquoi PAS par StackStork lui-même (leçon PR #1036, inopérante) : la clé ssh de st2 vers le VPS est une commande
# forcée ; st2 ne peut QUE remédier UNE unité nommée, jamais lister systemctl --user --failed du VPS. Le scan doit donc
# tourner SUR le VPS. Ce job tourne sur le nœud vps (raw_exec, user godadmin, XDG_RUNTIME_DIR=/run/user/1000, linger=yes),
# y liste les unités --user failed, saute les protégées (mêmes familles que la commande forcée) et les masquées (éteintes
# volontairement), et re-injecte chaque autre au webhook st2 (la commande forcée fait le reset-failed+restart). Invariant
# de sûreté vérifié en direct : une pause VOULUE est inactive/dead, jamais failed — ne toucher que failed ne réveille
# jamais une pause. Canari de bout en bout CHAQUE passage : une unité --user jetable (empire-veilleur-canari.service) est
# mise en échec puis doit redevenir active par la même chaîne, pendant qu'Hermès dort -> empire_veilleur_canari_ok 1.
#
# vps : le veilleur lit systemctl --user --failed du VPS (les unites --user n'existent que la, invisibles de la ruche) ; batch priorite 30, 150 MHz, ~1-2 min toutes les 10 min, jamais une charge durable ([F-18]).
#
# Relevé dans le collecteur textfile de node_exporter du VPS (empire_veilleur.prom, pré-créé godadmin par le rôle
# node_exporter, dossier à root ; écriture en place comme trufflehog/trivy #276/#114). Aucun secret dans Git : la clé
# St2-Api-Key est lue dans ~/empire-ia/secrets/st2_api_key (chmod 600, godadmin), jamais commitée. Pannes connues :
# docs/erreurs_connues/node_exporter.md et docs/erreurs_connues/stackstorm_pack.md.

job "veilleur-unites" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 30

  periodic {
    # toutes les 10 minutes, décalé de :00 encombré (minutes 3,13,23,33,43,53) ; jamais deux passages à la fois.
    crons            = ["3-59/10 * * * *"]
    prohibit_overlap = true
  }

  group "veilleur" {
    count = 1

    # contrainte : le scan systemctl --user et la commande forcée remedier_unite.sh vivent sur le VPS, le job doit y tourner (épinglage justifié par l'emplacement du service, comme canari-stackstorm sur la tour ; pas un choix arbitraire)
    constraint {
      attribute = "${node.unique.name}"
      value     = "vps"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    task "veilleur" {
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
      # Sans droits root : le veilleur ne pilote que les unités --user de godadmin ; la commande forcée côté VPS est le
      # garde-fou d'exécution (refuse les unités protégées et tout nom qui n'est pas *.service).
      user = "godadmin"

      env {
        HOME            = "/home/godadmin"
        XDG_RUNTIME_DIR = "/run/user/1000"
      }

      template {
        destination = "local/veilleur.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        export XDG_RUNTIME_DIR=/run/user/$(id -u)
        SORTIE=/var/lib/prometheus/node-exporter/empire_veilleur.prom
        ST2=http://100.64.0.2:8686
        KEY=$(tr -d ' \n\r\t' < "$HOME/empire-ia/secrets/st2_api_key" 2>/dev/null)
        CANARI=empire-veilleur-canari.service
        # Unites temporaires de systemd (systemd.unit(5), "Runtime units"). Jamais ~/.config/systemd : Falco surveille ce
        # dossier, et chaque passage y mettait falco-alerte-vps au rouge (01/01, #152).
        UD="$XDG_RUNTIME_DIR/systemd/user"

        failed=0
        postes=0
        proteg=0
        masq=0
        canari_ok=0

        ecrire() {  # $1 = empire_veilleur_canari_ok (0|1) ; écriture EN PLACE dans un fichier godadmin pré-créé (dossier root)
          ts=$(date +%s)
          {
            echo "# HELP empire_veilleur_canari_ok Actionneur independant du cerveau (MAPE-K Execute) : 1 = une unite --user jetable mise en echec a ete detectee, re-injectee au webhook st2 empire.remediation et RESTAUREE active pendant que le cerveau (Hermes) dort."
            echo "# TYPE empire_veilleur_canari_ok gauge"
            echo "empire_veilleur_canari_ok $1"
            echo "# HELP empire_veilleur_horodatage Heure du dernier passage du veilleur (secondes Unix)."
            echo "# TYPE empire_veilleur_horodatage gauge"
            echo "empire_veilleur_horodatage $ts"
            echo "# HELP empire_veilleur_failed Unites systemd --user en echec vues au dernier passage (canari compris)."
            echo "# TYPE empire_veilleur_failed gauge"
            echo "empire_veilleur_failed $failed"
            echo "# HELP empire_veilleur_postes Unites en echec re-injectees au webhook st2 empire.remediation au dernier passage."
            echo "# TYPE empire_veilleur_postes gauge"
            echo "empire_veilleur_postes $postes"
            echo "# HELP empire_veilleur_protegees Unites protegees vues en echec et NON touchees (hermes-gateway/ingestion/conscience/execution)."
            echo "# TYPE empire_veilleur_protegees gauge"
            echo "empire_veilleur_protegees $proteg"
            echo "# HELP empire_veilleur_masquees Unites masquees vues en echec et NON touchees (masque = eteint volontairement)."
            echo "# TYPE empire_veilleur_masquees gauge"
            echo "empire_veilleur_masquees $masq"
          } > "$SORTIE" 2>/dev/null || echo "VEILLEUR textfile non ecrit (pre-creation node_exporter requise): $SORTIE"
        }

        [ -n "$KEY" ] || { echo "cle St2-Api-Key absente ($HOME/empire-ia/secrets/st2_api_key)"; ecrire 0; exit 1; }

        # 1. Planter le canari : unite --user jetable, demarree puis tuee -> failed (preuve de bout en bout chaque passage).
        mkdir -p "$UD"
        printf '%s\n' '[Unit]' 'Description=Canari du veilleur d unites (jetable) - Empire IA' '[Service]' 'Type=simple' 'ExecStart=/bin/sleep 1200' 'Restart=no' > "$UD/$CANARI"
        systemctl --user daemon-reload
        systemctl --user reset-failed "$CANARI" 2>/dev/null
        systemctl --user start "$CANARI" 2>/dev/null
        sleep 1
        systemctl --user kill -s SIGKILL "$CANARI" 2>/dev/null
        j=0
        while [ "$j" -lt 5 ]; do
          j=$((j + 1)); sleep 1
          systemctl --user is-failed --quiet "$CANARI" 2>/dev/null && break
        done
        etat_canari=$(systemctl --user is-failed "$CANARI" 2>/dev/null)

        # 2. Scanner toutes les unites --user en echec ; re-injecter chaque non-protegee, non-masquee au webhook PROUVE.
        for u in $(systemctl --user list-units --state=failed --type=service --no-legend --plain 2>/dev/null | awk '{print $1}'); do
          failed=$((failed + 1))
          case "$u" in
            hermes-gateway*|ingestion-*|conscience-empire*|execution-empire*)
              proteg=$((proteg + 1)); echo "VEILLEUR protegee (non touchee): $u"; continue ;;
          esac
          load=$(systemctl --user show -p LoadState --value "$u" 2>/dev/null)
          if [ "$load" = masked ]; then
            masq=$((masq + 1)); echo "VEILLEUR masquee (non touchee): $u"; continue
          fi
          code=$(curl -s -o /dev/null -w '%%{http_code}' -X POST \
            -H "St2-Api-Key: $KEY" -H 'content-type: application/json' \
            --data "{\"unite\":\"$u\",\"cause\":\"unite en echec (veilleur, sans cerveau)\"}" \
            "$ST2/api/v1/webhooks/empire.remediation" 2>/dev/null)
          if [ "$code" = 202 ]; then
            postes=$((postes + 1)); echo "VEILLEUR re-injectee (HTTP 202): $u"
          else
            echo "VEILLEUR echec POST webhook (HTTP $code): $u"
          fi
        done

        # 3. Preuve bout en bout : le canari doit redevenir actif (commande forcee remedier_unite : reset-failed + restart).
        i=0
        while [ "$i" -lt 20 ]; do
          i=$((i + 1)); sleep 3
          if systemctl --user is-active --quiet "$CANARI" 2>/dev/null; then canari_ok=1; break; fi
        done

        # 4. Nettoyage du canari (jetable, aucune trace laissee).
        systemctl --user stop "$CANARI" 2>/dev/null
        systemctl --user reset-failed "$CANARI" 2>/dev/null
        rm -f "$UD/$CANARI"
        systemctl --user daemon-reload 2>/dev/null

        if [ "$canari_ok" = 1 ]; then
          echo "VEILLEUR_OK : canari mis en echec ($etat_canari) puis RESTAURE actif par empire.remediation (sans cerveau). failed=$failed postes=$postes protegees=$proteg masquees=$masq"
          ecrire 1
          exit 0
        fi
        echo "VEILLEUR_ECHEC : canari non restaure (etat apres echec=$etat_canari). failed=$failed postes=$postes protegees=$proteg masquees=$masq"
        ecrire 0
        exit 1
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["local/veilleur.sh"]
      }

      resources {
        cpu    = 150
        memory = 96
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
