# auto-soin du maillage (résilience réseau) : veilleur local qui, sur CHAQUE nœud Linux du maillage, relève si le lien Tailscale/Headscale
# est sain et, s'il est tombé, le re-« up » localement de façon idempotente (réutilise l'état déjà authentifié, aucune clé
# en clair), puis publie une preuve par le collecteur textfile de node_exporter. MAPE-K : la détection existe déjà
# (slo/tailscale.yaml, slo/wireguard.yaml, slo/maillage.yaml) ; ce module est l'ACTIONNEUR (Execute) qui manquait —
# un nœud hors maillage n'est plus joignable par Nomad et sort du rééquilibrage (candidat_present), d'où ce trou de
# résilience (un portable a reçu « WireGuard désactivé » et a quitté le maillage, puis s'est reconnecté seul : rien sur
# le nœud ne le rétablissait ni ne le mesurait par nœud). Job de type system : Nomad pose une allocation par client Linux
# éligible (VPS, tour, portable1-4, portable_linux/EliteBook WSL2), sans énumérer les nœuds.
#
# vps : le veilleur soigne le lien de maillage de la machine elle-même (il ne peut pas soigner le VPS depuis ailleurs) ;
#       empreinte très légère voulue pour tenir le VPS sous 55 % ([F-18]) : une boucle qui dort maillage_autosoin_intervalle
#       secondes, quelques pings qui s'arrêtent au premier pair joint, aucune boucle serrée, 20 MHz réservés.
#
# Privilège : raw_exec en root, nécessaire pour deux gestes de la MACHINE HÔTE que le compte de calcul non-root ne peut
# pas faire — « tailscale up » (réservé à root ou à l'opérateur Tailscale) et l'écriture dans le dossier textfile de
# node_exporter (/var/lib/prometheus/node-exporter, root:0755). Même posture que node_exporter (/ monté, hôte) et que les
# unités socle empire-nomad-batterie/-secteur qui agissent root sur la machine. Aucun réseau exposé, aucun port ouvert.
# Pannes connues et sens du module : docs/fonctionnalites et slo/maillage-autosoin.yaml.

job "maillage-autosoin" {
  datacenters = ["empire"]
  type        = "system"
  # Priorité basse : un veilleur ne préempte jamais un vrai travail ; il est lui-même préemptable.
  priority = 40

  # Le portable Windows n'a pas de client Nomad Linux (son hôte porte Tailscale, relevé par icmp_maillage) ;
  # l'Ubuntu WSL2 de l'EliteBook, lui, est un client Linux et est couvert.
  # contrainte : matériel : binaire Linux (kernel.name == linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # contrainte : machine qui annonce son adresse du maillage (meta.maillage_ip) : elle est membre du maillage à soigner.
  constraint {
    attribute = "${meta.maillage_ip}"
    operator  = "is_set"
  }

  update {
    max_parallel     = 1
    min_healthy_time = "15s"
    healthy_deadline = "2m"
    auto_revert      = true
  }

  group "veilleur" {
    # Une allocation par nœud (type system) ; pas de réseau, pas de port, pas de disque éphémère.
    restart {
      attempts = 10
      interval = "10m"
      delay    = "15s"
      mode     = "delay"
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
      # root : requis pour « tailscale up » (re-up du lien) et l'écriture du textfile de node_exporter sur l'hôte.
      user = "root"

      config {
        command = "/bin/sh"
        # Chemin relatif voulu : raw_exec tourne dans le dossier de la tâche ; un /local absolu y est ramené en relatif
        # (panne connue raw_exec, docs/erreurs_connues). Le script est rendu par le bloc template ci-dessous.
        args = ["local/maillage-autosoin.sh"]
      }

      template {
        destination = "local/maillage-autosoin.sh"
        change_mode = "restart"
        perms       = "0755"
        # Script POSIX sh, aucun {{ }} ni ${ } : rendu verbatim. Aucune clé, aucun secret. Idempotent et non destructeur :
        # « tailscale up » n'est lancé QUE si le lien est tombé, et il est un no-op quand le lien est déjà sain.
        data = <<-EOT
        #!/bin/sh
        # Veilleur d'auto-soin du maillage (module 590). Relève la santé du lien, répare localement si possible, publie la
        # preuve pour node_exporter. Jamais de coupure d'un lien sain ; tout échec de réparation est sans effet (|| true).
        set -u
        INTERVALLE=300
        PROM=/var/lib/prometheus/node-exporter/empire_maillage_autosoin.prom
        # Pairs de référence du maillage (adresses 100.64.0.x, lues dans etat/nomad5_elitebook.txt et host_vars) : le nœud
        # est joignable s'il atteint au moins UN pair distinct de lui-même.
        PAIRS="100.64.0.1 100.64.0.2 100.64.0.4 100.64.0.5 100.64.0.6"

        adresse_self() {
          # IP du maillage de ce nœud : le CLI tailscale s'il est là, sinon l'adresse 100.64.0.x de l'hôte (cas WSL où
          # Tailscale tourne côté Windows et WSL voit la même 100.64.x en réseau miroir).
          ip=$(tailscale ip -4 2>/dev/null | head -n1)
          [ -n "$ip" ] && { echo "$ip"; return; }
          ip -4 -o addr 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | grep -E '^100\.' | head -n1
        }

        pair_joignable() {
          self="$1"
          for p in $PAIRS; do
            [ "$p" = "$self" ] && continue
            if ping -c1 -W2 "$p" >/dev/null 2>&1; then return 0; fi
          done
          return 1
        }

        ecrire() {
          tmp="$PROM.$$"
          {
            echo "# HELP empire_maillage_autosoin_lien Lien du maillage sain sur ce noeud (1) ou tombe (0), releve par le veilleur d'auto-soin."
            echo "# TYPE empire_maillage_autosoin_lien gauge"
            echo "empire_maillage_autosoin_lien $1"
            echo "# HELP empire_maillage_autosoin_reparations_total Nombre de re-up tentes par le veilleur depuis son demarrage."
            echo "# TYPE empire_maillage_autosoin_reparations_total counter"
            echo "empire_maillage_autosoin_reparations_total $2"
            echo "# HELP empire_maillage_autosoin_reparable Le noeud peut-il re-up localement (client tailscale pilotable ici) : 1 oui, 0 non (p.ex. WSL, lien cote Windows)."
            echo "# TYPE empire_maillage_autosoin_reparable gauge"
            echo "empire_maillage_autosoin_reparable $3"
            echo "# HELP empire_maillage_autosoin_releve_timestamp_seconds Heure du dernier releve du veilleur."
            echo "# TYPE empire_maillage_autosoin_releve_timestamp_seconds gauge"
            echo "empire_maillage_autosoin_releve_timestamp_seconds $(date +%s)"
          } > "$tmp" 2>/dev/null && mv "$tmp" "$PROM" 2>/dev/null || rm -f "$tmp" 2>/dev/null
        }

        reparations=0
        while :; do
          self=$(adresse_self)
          reparable=0
          if command -v tailscale >/dev/null 2>&1 && [ -n "$self" ]; then reparable=1; fi

          lien=0
          if pair_joignable "$self"; then lien=1; fi

          if [ "$lien" -eq 0 ] && [ "$reparable" -eq 1 ]; then
            # Re-up idempotent : reutilise l'etat deja authentifie, aucune cle en clair. No-op si deja up. Si des reglages
            # differeraient, tailscale up refuse sans rien changer (lien sain jamais coupe) : echec sans effet.
            tailscale up >/dev/null 2>&1 || true
            reparations=$((reparations + 1))
            self=$(adresse_self)
            if pair_joignable "$self"; then lien=1; fi
          fi

          ecrire "$lien" "$reparations" "$reparable"
          sleep "$INTERVALLE"
        done
        EOT
      }

      resources {
        cpu        = 20
        memory     = 32
        memory_max = 64
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
