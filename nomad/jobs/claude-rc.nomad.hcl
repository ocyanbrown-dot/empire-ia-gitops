# Registre 5 : Claude Code + Remote Control (claude remote-control, mode serveur) devient un job Nomad, sans machine
# imposée. Ocyan 19/12 (heure de Toronto) : 9:26 PM « il faudrait que le jeton des sessions soit sur Nomad » ; 9:29 PM
# « on ferme le remote control partout et on peut mettre un remote control sur Nomad » ; 9:35 PM « tu l'enlèves au vps
# aussi. uniquement nomad l'aura ». Seul autre hôte Remote Control permis : le PC Windows d'Ocyan (école, hors dépôt).
#
# Rien d'inventé : la commande officielle « claude remote-control » (code.claude.com/docs/en/remote-control), lancée
# par le pilote raw_exec sous godadmin, avec le binaire officiel de la release (bucket de distribution d'Anthropic,
# somme SHA-256 du manifest.json de la version) apporté par le bloc artifact : aucun binaire de l'hôte n'est requis.
#
# Jeton : Remote Control n'accepte que la connexion claude.ai complète (fichier .credentials.json) ; ni
# CLAUDE_CODE_OAUTH_TOKEN (setup-token) ni ANTHROPIC_API_KEY (doc officielle, dépannage). Le fichier vit dans la
# variable Nomad nomad/jobs/claude-rc (clé credentials), rangée une fois par le play « Jobs Nomad » depuis la tour
# (seulement si elle manque), jamais dans Git. La tâche le pose en 0600 dans ~/.claude de la machine où Nomad la
# place ; la tâche « jeton » rend à la variable le fichier rafraîchi par Claude Code (API des tâches de Nomad, identité
# de charge), pour que l'allocation suivante, sur n'importe quelle machine, reparte du jeton du jour.
#
# Route naturelle (PR 642) : la tâche reçoit l'identité « passerelle » et les variables standard comme toutes les autres.
# Remote Control refuse ANTHROPIC_BASE_URL et ANTHROPIC_AUTH_TOKEN (« Remote Control is only available when using
# Claude via api.anthropic.com », « requires claude.ai subscription auth ») : seules ces deux variables sont ôtées du
# processus claude (env -u), docs/erreurs_connues/claude_rc.md ligne 3.
#
# Machine : toute machine Linux qui annonce meta.sessions_claude=oui (posée par le play « Jobs Nomad » depuis host_vars),
# c'est-à-dire qui a ce que la tour donne à une session : compte godadmin, git, ssh vers les machines, Ansible
# (/opt/empire-ansible). La tâche « outils » le vérifie avant le départ ; s'il manque un outil, l'allocation échoue et
# Nomad la replace ailleurs. Push et PR : par le VPS (gh y est connecté), comme depuis la tour.
#
# Sonde au corps (fiche 5, Gatus 108) : la tâche « etat » écrit dans la variable Nomad nomad/jobs/claude-rc/etat
# connecte=true seulement si la dernière ligne d'état de Remote Control est « Connected ». Gatus lit [BODY].Items.connecte.
locals {
  # Version figée (même version que la tour au 19/12) ; somme de manifest.json de la release, plateforme linux-x64.
  claude_version = "2.1.337"
  claude_sha256_version = "2.1.337"
  claude_sha256  = "e102f5752019657477a0f39f9c8eed2bab7bf99e6adbbe4be10f939a8990e282"
  claude_dist    = "https://storage.googleapis.com/claude-code-dist-86c565f3-f756-42ad-8dfa-d59b1c096819/claude-code-releases"
}

job "claude-rc" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 70

  # contrainte : matériel : commande Linux (binaire linux-x64 de la release).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  # contrainte : plafond du VPS (55 %, [F-18]) : Hermes y garde sa place ; l'hôte et ses sessions vont ailleurs.
  constraint {
    attribute = "${node.class}"
    operator  = "!="
    value     = "leger"
  }

  # contrainte : outils : machine qui donne à une session ce que la tour donne (git, ssh, Ansible, dépôt GitOps, compte godadmin).
  constraint {
    attribute = "${meta.sessions_claude}"
    value     = "oui"
  }

  group "rc" {
    count = 1

    restart {
      attempts = 3
      interval = "10m"
      delay    = "20s"
      mode     = "fail"
    }

    reschedule {
      delay          = "30s"
      delay_function = "exponential"
      max_delay      = "10m"
      unlimited      = true
    }

    update {
      max_parallel     = 1
      health_check     = "task_states"
      min_healthy_time = "20s"
      healthy_deadline = "5m"
    }

    # Avant le départ : la machine a-t-elle les outils d'une session ? Sinon échec, et Nomad replace ailleurs.
    task "outils" {
      driver = "raw_exec"
      user   = "godadmin"

      lifecycle {
        hook    = "prestart"
        sidecar = false
      }

      env {
        HOME = "/home/godadmin"
        PATH = "/opt/empire-ansible/bin:/home/godadmin/.local/bin:/usr/local/bin:/usr/bin:/bin"
      }

      config {
        command = "/bin/bash"
        args    = ["-c", "for o in git ssh ansible-playbook python3 nomad; do command -v $o >/dev/null || { echo \"outil absent : $o\"; exit 1; }; done; test -r /home/godadmin/.ssh/config && test -d /home/godadmin/empire-ia-gitops/.git && echo outils-ok"]
      }

      resources {
        cpu    = 50
        memory = 50
      }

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
    }

    task "claude-rc" {
      driver       = "raw_exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "30s"

      artifact {
        source      = "${local.claude_dist}/${local.claude_version}/linux-x64/claude"
        destination = "local/claude"
        mode        = "file"
        options {
          checksum = "sha256:${local.claude_sha256}"
        }
      }

      env {
        HOME = "/home/godadmin"
        PATH = "/opt/empire-ansible/bin:/home/godadmin/.local/bin:/usr/local/bin:/usr/bin:/bin"
        # Le binaire vient de l'artifact : jamais de mise à jour en place (erreur connue « The program file this Remote
        # Control started from is gone »). Une montée de version passe par ce fichier.
        DISABLE_AUTOUPDATER = "1"
        # Nom des sessions dans claude.ai : la machine où Nomad a placé l'hôte.
        CLAUDE_REMOTE_CONTROL_SESSION_NAME_PREFIX = "nomad-${node.unique.name}"
        ANSIBLE_COLLECTIONS_PATH                  = "/opt/empire-ansible/collections"
      }

      # Jeton des sessions (fichier .credentials.json de la connexion claude.ai), rendu 0600 à godadmin.
      # change_mode noop : la tâche « jeton » réécrit la variable avec le fichier rafraîchi ; jamais de redémarrage pour ça.
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/claude-rc" -}}{{- with nomadVar "nomad/jobs/claude-rc" -}}{{ .credentials.Value }}{{- end -}}{{- end -}}
        EOT
        destination = "secrets/credentials.json"
        perms       = "0600"
        uid         = 1000
        gid         = 1000
        change_mode = "noop"
      }

      # Consignes du dossier des sessions (pont avec Hermes) : l'ancien hôte du VPS lançait Claude Duet dans ~/duet ; ici,
      # chaque session sait où trouver ce rôle et les outils de la tour, quelle que soit la machine choisie par Nomad.
      template {
        destination = "local/CLAUDE.md"
        change_mode = "noop"
        data        = <<-EOT
        # Sessions de l'hôte Remote Control de Nomad (job claude-rc, nomad/jobs/claude-rc.nomad.hcl)

        Cet hôte est le seul Remote Control du système (Ocyan 19/12 9:35 PM ET « uniquement nomad l'aura »). Nomad l'a
        placé sur la machine {{ env "node.unique.name" }} ; il peut en changer.

        - Pont avec Hermes (rôle Claude Duet) : ses consignes sont dans ~/duet/CLAUDE.md du VPS. Sur le VPS
          (hostname srv1928513) : `cd ~/duet`. Ailleurs : `ssh vps`, puis `cd ~/duet`.
        - Dépôt GitOps : ~/empire-ia-gitops (travailler dans un git worktree à soi). Push, issues et PR : par le VPS,
          où gh est connecté.
        - Ansible : /opt/empire-ansible/bin, collections dans ANSIBLE_COLLECTIONS_PATH.
        - Notes entre sessions : ~/relais/. Heures données à Ocyan : heure de Toronto.
        EOT
      }

      template {
        destination = "local/lancer.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        # Lancement de l'hôte Remote Control (dossier de travail ~/sessions, confiance et confirmation déjà données).
        set -eu
        test -s "$NOMAD_SECRETS_DIR/credentials.json" || { echo "jeton absent de la variable nomad/jobs/claude-rc"; exit 1; }
        # L'artifact appartient à l'agent (root) : copie exécutable de cette version dans le cache de godadmin.
        B="$HOME/.cache/claude-rc/claude-${local.claude_version}"
        install -d -m 0700 "$HOME/.cache/claude-rc"
        cmp -s "$NOMAD_TASK_DIR/claude" "$B" || install -m 0700 "$NOMAD_TASK_DIR/claude" "$B"
        install -d -m 0700 "$HOME/.claude"
        install -m 0600 "$NOMAD_SECRETS_DIR/credentials.json" "$HOME/.claude/.credentials.json"
        D="$HOME/sessions"
        install -d -m 0755 "$D"
        # Le dossier personnel ne garde jamais la confiance (« trust lasts for this run only »), et sans terminal la
        # question ne peut être posée (« Workspace not trusted ») : d'où ~/sessions, dont la confiance est enregistrée
        # dans ~/.claude.json, avec la confirmation unique de Remote Control (remoteDialogSeen).
        python3 - "$HOME/.claude.json" "$D" <<'PY'
        import json, os, sys
        f, d = sys.argv[1], sys.argv[2]
        c = json.load(open(f)) if os.path.exists(f) else {}
        p = c.setdefault("projects", {}).setdefault(d, {})
        if c.get("remoteDialogSeen") is not True or p.get("hasTrustDialogAccepted") is not True:
            c["remoteDialogSeen"] = True
            p["hasTrustDialogAccepted"] = True
            t = f + ".nomad"
            with open(t, "w") as o:
                json.dump(c, o, indent=2)
            os.chmod(t, 0o600)
            os.replace(t, f)
        PY
        # La mémoire des sessions reste celle du dossier personnel (même MEMORY.md qu'avant).
        install -d "$HOME/.claude/projects/-home-godadmin/memory" "$HOME/.claude/projects/-home-godadmin-sessions"
        [ -e "$HOME/.claude/projects/-home-godadmin-sessions/memory" ] || ln -s ../-home-godadmin/memory "$HOME/.claude/projects/-home-godadmin-sessions/memory"
        install -m 0644 "$NOMAD_TASK_DIR/CLAUDE.md" "$D/CLAUDE.md"
        cd "$D"
        exec env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN "$B" remote-control \
          --permission-mode bypassPermissions --spawn same-dir --capacity 32
        EOT
      }

      config {
        command = "local/lancer.sh"
      }

      resources {
        cpu    = 1000
        memory = 2048
      }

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
    }

    # Rend à la variable Nomad le jeton rafraîchi par Claude Code (toutes les 2 min, seulement s'il a changé), par
    # l'API des tâches de Nomad (socket de l'allocation, identité de charge par défaut) : la prochaine allocation, où
    # qu'elle soit, repart du jeton du jour.
    task "jeton" {
      driver = "raw_exec"
      user   = "godadmin"

      lifecycle {
        hook    = "poststart"
        sidecar = true
      }

      identity {
        env = true
      }

      env {
        HOME = "/home/godadmin"
      }

      template {
        destination = "local/rendre.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        f="$HOME/.claude/.credentials.json"
        while true; do
          if [ -s "$f" ] && python3 -c 'import json,sys; json.load(open(sys.argv[1]))["claudeAiOauth"]' "$f" 2>/dev/null; then
            actuel=$(nomad var get -item=credentials nomad/jobs/claude-rc 2>/dev/null || true)
            if [ "$actuel" != "$(cat "$f")" ]; then
              nomad var put -force nomad/jobs/claude-rc credentials=@"$f" >/dev/null && echo "$(date -Is) jeton rendu à la variable"
            fi
          fi
          sleep 120
        done
        EOT
      }

      config {
        command = "local/rendre.sh"
      }

      resources {
        cpu    = 20
        memory = 64
      }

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
    }

    # État vu de l'hôte, pour la sonde au corps (Gatus 108) : toutes les 2 min et à chaque changement, la dernière ligne
    # d'état de Remote Control dans le journal de la tâche claude-rc (« Connected », « Reconnecting »...) est écrite dans
    # la variable Nomad nomad/jobs/claude-rc/etat (API des tâches, identité de charge). Gatus la lit à adresse fixe
    # (API de Nomad) quelle que soit la machine : [BODY].Items.connecte == true. À l'arrêt, connecte=false.
    task "etat" {
      driver = "raw_exec"
      user   = "godadmin"

      lifecycle {
        hook    = "poststart"
        sidecar = true
      }

      identity {
        env = true
      }

      env {
        HOME    = "/home/godadmin"
        MACHINE = "${node.unique.name}"
      }

      template {
        destination = "local/etat.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        set -u
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        poser() { nomad var put -force nomad/jobs/claude-rc/etat connecte="$1" etat="$2" environnement="$3" occupees="$${4:-0}" machine="$MACHINE" horodatage="$(date -Is)" >/dev/null; }
        # Sessions de cet hôte en plein travail (fichiers d'état de Claude Code, statut autre que idle, processus vivant) :
        # le canari ne relance l'hôte que si ce nombre vaut 0.
        occupees() { python3 -c 'import glob,json,os
        n=0
        for f in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
            try: d=json.load(open(f))
            except Exception: continue
            if d.get("cwd")==os.path.expanduser("~/sessions") and d.get("bridgeSessionId") and d.get("status")!="idle" and os.path.exists("/proc/%s" % d.get("pid")): n+=1
        print(n)'; }
        trap 'poser false arret "" ; exit 0' TERM INT
        avant=""; n=0
        while true; do
          j=$(ls -t "$NOMAD_ALLOC_DIR"/logs/claude-rc.stdout.* 2>/dev/null | head -1)
          t=$( [ -n "$j" ] && tail -c 200000 "$j" || true)
          e=$(printf '%s' "$t" | grep -aoE 'Connected|Reconnecting|Disconnected|Connecting' | tail -1)
          v=$(printf '%s' "$t" | grep -aoE 'environment=env_[A-Za-z0-9]+' | tail -1 | cut -d= -f2)
          c=false; [ "$e" = Connected ] && c=true
          o=$(occupees 2>/dev/null || echo 1)
          if [ "$c$e$v$o" != "$avant" ] || [ $n -ge 4 ]; then poser "$c" "$${e:-aucun}" "$v" "$o" && avant="$c$e$v$o" && n=0; fi
          n=$((n+1)); sleep 30 & wait $!
        done
        EOT
      }

      config {
        command = "local/etat.sh"
      }

      resources {
        cpu    = 20
        memory = 64
      }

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
    }
  }
}
