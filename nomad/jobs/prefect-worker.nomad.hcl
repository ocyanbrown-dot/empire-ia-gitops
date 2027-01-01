# [R-18] point 3 (Ocyan 18/12 21:51Z, « parfait ») : les workers Prefect tournent comme jobs Nomad, sans machine
# imposée. Type « system » : Nomad pose un worker sur chaque machine du groupe « default » (le portable compris depuis
# qu'il y est), et en pose un sur toute machine qui le rejoint, sans commande. Prefect décide QUOI lancer et donne
# chaque exécution au worker libre du pool eau ; Nomad décide OÙ. Aucune intégration officielle Prefect vers Nomad
# n'existe : rien d'inventé, c'est la commande officielle « prefect worker start » lancée par le pilote raw_exec.
# Chaque client Nomad annonce dans sa meta sa file Prefect et sa limite (VPS 1, tour 4, portable 2, Ocyan 16/12
# 18:53 UTC) : le job les lit pour nommer le worker, il ne vise aucune machine.
# Soumis par le play « Jobs Nomad » de site.yml (tout fichier de nomad/jobs, nomad job plan puis nomad job run).
# Contrainte « is_set » sur meta.prefect_file : vise toute machine qui annonce sa file Prefect, aucune en particulier.
# Tant que la meta n'est pas posée sur un client (rôle nomad, minuterie root), Nomad n'y pose pas de worker : jamais un
# worker sans file ni limite.
# Portable sur batterie : « nomad node drain -enable » arrête son worker, « -disable » le repose (rôle portable_windows).
# File « nomad » (coordination 18/12 22:46Z, Ocyan « Charge-le à 85% maximum ») : le travail partagé sans machine
# imposée (scan TruffleHog quotidien d'abord) y est déposé ; tout worker posé par Nomad l'écoute, sauf celui du VPS, que
# le plafond d'Ocyan garde sous 30 % (18/12 19:23Z, [R-12]) : le groupe « vps » garde sa file et commun seulement.

# Reprise (19/12, coordination 01:49Z) : chaque groupe donne aux flux le battement de cœur de Prefect (60 s, lu par
# l'automatisation reprise-sans-battement-vers-crashed du rôle verite), la persistance des résultats et l'adresse du
# stockage partagé des résultats (sftp vers la tour) ; la clé SSH arrive par la variable Nomad nomad/jobs/prefect-worker,
# donnée au worker dans son environnement (EMPIRE_RESULTATS_CLE_B64). Cloisonnement (19/12) : la clé n'ouvre que le
# compte système prefect-resultats de la tour, enfermé par sshd (ChrootDirectory /srv/prefect-resultats, ForceCommand
# internal-sftp, rôle prefect_worker tasks/resultats_racine.yml, passage root) ; /resultats est le chemin vu dans
# l'enfermement. Tant que le passage root n'a pas posé ce compte, la connexion échoue et les flux gardent leurs
# résultats sur la machine (fuites_depot.py), sans échec.
# vps : job system, le VPS garde son propre worker (groupe « vps », sa file et commun seulement, limite 1) ([F-18]).
# conteneur (19/12, issue #237) : client qui annonce meta.prefect_conteneur=oui (Ubuntu de WSL2 du portable). Le worker y
# tourne dans l'image officielle prefecthq/prefect (git et Python compris), avec Docker et cpu_hard_limit : le worker et
# les flux qu'il lance (type process, dans le même conteneur) ne dépassent jamais sa part resources.cpu. Il écoute sa file,
# commun et nomad ; TruffleHog (flux fuites-depot de la file nomad), absent de l'image, arrive par le bloc artifact de
# Nomad (release officielle, somme SHA-256 vérifiée) dans /local, mis devant dans le PATH.
locals {
  # renovate: datasource=docker depName=prefecthq/prefect
  prefect_image = "3.9.9-python3.12@sha256:cb6874b745d3c61b0bcfd6a1d65c6bf7bd1427aaceea203625ce5923ce8a61f8"
  # renovate: datasource=github-releases depName=trufflesecurity/trufflehog extractVersion=^v(?<version>.+)$
  trufflehog_version = "3.101.0"
  # Somme de trufflehog_3.101.0_linux_amd64.tar.gz (champ digest de l'API des releases GitHub, lue le 31/12).
  trufflehog_sha256_version = "3.101.0"
  trufflehog_sha256         = "6e23e5a51c4be627243c31300c3b00f0aa8582d8de691c6be1d0a0b4e4108b67"
}

job "prefect-worker" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 60

  # contrainte : machine qui annonce une file Prefect (aucune en particulier) : jamais un worker sans file ni limite.
  constraint {
    attribute = "${meta.prefect_file}"
    operator  = "is_set"
  }

  group "linux" {
    # contrainte : matériel : commande Linux (prefect worker start sous Linux).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : plafond : le worker du VPS a son groupe à part, limité à sa file et commun (VPS 30 % max, [F-18]).
    constraint {
      attribute = "${meta.prefect_file}"
      operator  = "!="
      value     = "vps"
    }

    # Un client sans binaire prefect sur l'hôte (meta.prefect_conteneur=oui) a son worker dans le groupe « conteneur ».
    # contrainte : matériel : pas de binaire prefect sur l'hôte des clients prefect_conteneur=oui.
    constraint {
      attribute = "${meta.prefect_conteneur}"
      operator  = "!="
      value     = "oui"
    }

    # Coupure courte du chef Nomad (issue #796) : le worker et son flux en cours restent en place, au lieu d'être
    # remplacés après un seul battement manqué (30/12 18:16Z, flux appels-repetes tué).
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver       = "raw_exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      env {
        HOME                               = "/home/godadmin"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
        PREFECT_FLOWS_HEARTBEAT_FREQUENCY  = "60"
        EMPIRE_RESULTATS_HOTE              = "100.64.0.2"
        EMPIRE_RESULTATS_DOSSIER           = "/resultats"
        EMPIRE_RESULTATS_UTILISATEUR       = "prefect-resultats"
      }

      # Reprise : clé SSH du stockage partagé des résultats (dossier de la tour, sftp), rangée par la tour dans la
      # variable Nomad nomad/jobs/prefect-worker (rôle prefect_worker), jamais dans Git. Donnée au worker par son
      # environnement (base64), pas par un fichier : un fichier rendu par Nomad appartient à l'agent (root) et le worker
      # (godadmin) ne pourrait pas le lire en 0600. Le fichier d'environnement reste à root en 0600 (Nomad le lit seul ;
      # le dossier des secrets de raw_exec est ouvert à tous). Le flux écrit la clé en 0600 dans le profil du compte
      # qui le lance. Essai local Nomad 1.10.5 (19/12) : clé rendue octet pour octet ; sans variable, la tâche démarre.
      # nomadVarExists ne bloque pas : sans la variable, rien n'est donné, le worker démarre quand même et les flux
      # gardent leurs résultats sur la machine. change_mode noop : jamais de redémarrage du worker pour la clé (il
      # couperait les flux en cours, la chaîne du Reel comprise) ; une clé arrivée après le démarrage sert au suivant.
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/prefect-worker" -}}{{- with nomadVar "nomad/jobs/prefect-worker" -}}
        EMPIRE_RESULTATS_CLE_B64={{ .cle_resultats.Value | base64Encode }}
        {{- end -}}{{- end }}
        EOT
        destination = "secrets/resultats.env"
        env         = true
        perms       = "0600"
        change_mode = "noop"
      }

      # Registre 584, BERTopic (FOCUS point 2) : clés du projet Langfuse et jeton Gatus du flux bertopic-groupes (file
      # nomad), rangés par le passage du VPS dans la variable Nomad de cette tâche (nomad/jobs/prefect-worker/linux/prefect,
      # rôle prefect_worker, tasks/bertopic.yml), jamais dans Git. Mêmes règles que la clé des résultats : environnement,
      # fichier 0600 lu par Nomad seul, jamais bloquant (sans la variable, rien n'est donné et le flux dit « clés Langfuse
      # absentes »), change_mode noop (une valeur changée sert au prochain départ du worker). .Value : NomadVarItem.
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/prefect-worker/linux/prefect" -}}{{- with nomadVar "nomad/jobs/prefect-worker/linux/prefect" -}}
        LANGFUSE_PUBLIC_KEY={{ .LANGFUSE_PUBLIC_KEY.Value }}
        LANGFUSE_SECRET_KEY={{ .LANGFUSE_SECRET_KEY.Value }}
        GATUS_TOKEN={{ .GATUS_TOKEN.Value }}
        {{- end -}}{{- end }}
        EOT
        destination = "secrets/flux.env"
        env         = true
        perms       = "0600"
        change_mode = "noop"
      }

      # Liaison any-to-any (Ocyan 31/12) : l'adresse du serveur Prefect vient du catalogue Nomad
      # (nomadService), jamais codée en dur : autoroute directe vers le serveur où qu'il soit, aucun
      # appareil exclu. change_mode restart : si le serveur bouge, le worker le suit tout seul.
      template {
        destination = "secrets/prefect-api.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api
        EOT
      }

      # Liaison any-to-any : l'adresse de RSSHub (module 337, service Nomad « rsshub » annonçant son adresse du maillage)
      # vient du catalogue Nomad, jamais codée en dur, pour que le flux Horizon (#336, file tour) suive RSSHub où qu'il
      # soit placé. Ligne vide si RSSHub n'est pas découvrable : aucune RSSHUB_URL n'est posée et le flux retombe sur son
      # défaut. change_mode noop (et non restart comme PREFECT_API_URL, essentiel au worker) : un déplacement de RSSHub ne
      # doit JAMAIS redémarrer le worker ni couper un flux en cours (la chaîne du Reel comprise) ; la nouvelle adresse est
      # prise au prochain (re)démarrage du worker. Seul le flux Horizon lit RSSHUB_URL.
      template {
        destination = "secrets/rsshub.env"
        env         = true
        change_mode = "noop"
        data        = <<-EOT
        {{ range nomadService "rsshub" }}RSSHUB_URL=http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      config {
        command = "/home/godadmin/.local/bin/prefect"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun", "--work-queue", "nomad",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      # Les flux de type process tournent dans le cgroup de cette tâche (raw_exec) : sa limite mémoire est aussi la leur.
      # 20/12 02:13Z, flux bertopic-groupes (registre 584) tué par le noyau à 300 Mo (« Memory cgroup out of memory »,
      # oom_memcg=…prefect.scope, Crashed SIGKILL). La réserve reste 300 (placement inchangé) ; memory_max, plafond dur
      # (surcharge mémoire de l'ordonnanceur de Nomad, activée, comme le groupe conteneur), laisse un flux monter à 3 Go.
      resources {
        cpu        = 100
        memory     = 300
        memory_max = 3072
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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

  group "conteneur" {
    # contrainte : matériel : image Linux.
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : matériel : client sans binaire prefect sur l'hôte, qui l'annonce (meta.prefect_conteneur=oui).
    constraint {
      attribute = "${meta.prefect_conteneur}"
      value     = "oui"
    }

    # contrainte : matériel : Docker installé et sain sur la machine.
    constraint {
      attribute = "${attr.driver.docker}"
      value     = "1"
    }

    # Coupure courte du chef Nomad (issue #796) : le worker et son flux en cours restent en place, au lieu d'être
    # remplacés après un seul battement manqué (30/12 18:16Z, flux appels-repetes tué).
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver       = "docker"
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      env {
        # TruffleHog de l'artifact (/local) devant le PATH de l'image (python et prefect dans /usr/local/bin).
        PATH = "/local:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
        PREFECT_FLOWS_HEARTBEAT_FREQUENCY  = "60"
        EMPIRE_RESULTATS_HOTE              = "100.64.0.2"
        EMPIRE_RESULTATS_DOSSIER           = "/resultats"
        EMPIRE_RESULTATS_UTILISATEUR       = "prefect-resultats"
        # Stockage des résultats par sftp : même paramiko que le worker Windows (prefect-3.9.8-paramiko-5.1.0). Variable
        # officielle de l'image prefecthq/prefect (entrypoint.sh), installée au départ du conteneur.
        EXTRA_PIP_PACKAGES = "paramiko==5.1.0"
      }

      # TruffleHog : release officielle linux_amd64, somme vérifiée par go-getter avant décompression dans /local.
      artifact {
        source      = "https://github.com/trufflesecurity/trufflehog/releases/download/v${local.trufflehog_version}/trufflehog_${local.trufflehog_version}_linux_amd64.tar.gz"
        destination = "local"
        options {
          checksum = "sha256:${local.trufflehog_sha256}"
        }
      }

      # Reprise : même clé que les autres groupes, par l'environnement (voir le groupe linux).
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/prefect-worker" -}}{{- with nomadVar "nomad/jobs/prefect-worker" -}}
        EMPIRE_RESULTATS_CLE_B64={{ .cle_resultats.Value | base64Encode }}
        {{- end -}}{{- end }}
        EOT
        destination = "secrets/resultats.env"
        env         = true
        perms       = "0600"
        change_mode = "noop"
      }

      # Liaison any-to-any (Ocyan 31/12) : l'adresse du serveur Prefect vient du catalogue Nomad
      # (nomadService), jamais codée en dur : autoroute directe vers le serveur où qu'il soit, aucun
      # appareil exclu. change_mode restart : si le serveur bouge, le worker le suit tout seul.
      template {
        destination = "secrets/prefect-api.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api
        EOT
      }

      config {
        # Plafond dur du pilote docker : le worker et ses flux ne dépassent jamais resources.cpu.
        cpu_hard_limit = true
        image          = "prefecthq/prefect:${local.prefect_image}"
        # Réseau de la machine : le serveur Prefect et le stockage des résultats sont joints par le maillage (100.64.0.2).
        network_mode = "host"
        command      = "prefect"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun", "--work-queue", "nomad",
                "--name", "${node.unique.name}-docker-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      # Part de départ (limite 2 flux) : se règle ensuite sur la mesure (tache_nomad:cpu_mhz:pic_1j, [F-25] point 6).
      resources {
        cpu        = 4000
        memory     = 2048
        memory_max = 6144
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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

  group "vps" {
    # contrainte : matériel : commande Linux (prefect worker start sous Linux).
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : plafond : groupe du VPS, limité à sa file et commun (VPS 30 % max, [F-18]).
    constraint {
      attribute = "${meta.prefect_file}"
      value     = "vps"
    }

    # Coupure courte du chef Nomad (issue #796) : le worker et son flux en cours restent en place, au lieu d'être
    # remplacés après un seul battement manqué (30/12 18:16Z, flux appels-repetes tué).
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver       = "raw_exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      env {
        HOME                               = "/home/godadmin"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
        PREFECT_FLOWS_HEARTBEAT_FREQUENCY  = "60"
        EMPIRE_RESULTATS_HOTE              = "100.64.0.2"
        EMPIRE_RESULTATS_DOSSIER           = "/resultats"
        EMPIRE_RESULTATS_UTILISATEUR       = "prefect-resultats"
      }

      # Reprise : clé SSH du stockage partagé des résultats (dossier de la tour, sftp), rangée par la tour dans la
      # variable Nomad nomad/jobs/prefect-worker (rôle prefect_worker), jamais dans Git. Donnée au worker par son
      # environnement (base64), pas par un fichier : un fichier rendu par Nomad appartient à l'agent (root) et le worker
      # (godadmin) ne pourrait pas le lire en 0600. Le fichier d'environnement reste à root en 0600 (Nomad le lit seul ;
      # le dossier des secrets de raw_exec est ouvert à tous). Le flux écrit la clé en 0600 dans le profil du compte
      # qui le lance. Essai local Nomad 1.10.5 (19/12) : clé rendue octet pour octet ; sans variable, la tâche démarre.
      # nomadVarExists ne bloque pas : sans la variable, rien n'est donné, le worker démarre quand même et les flux
      # gardent leurs résultats sur la machine. change_mode noop : jamais de redémarrage du worker pour la clé (il
      # couperait les flux en cours, la chaîne du Reel comprise) ; une clé arrivée après le démarrage sert au suivant.
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/prefect-worker" -}}{{- with nomadVar "nomad/jobs/prefect-worker" -}}
        EMPIRE_RESULTATS_CLE_B64={{ .cle_resultats.Value | base64Encode }}
        {{- end -}}{{- end }}
        EOT
        destination = "secrets/resultats.env"
        env         = true
        perms       = "0600"
        change_mode = "noop"
      }

      # Liaison any-to-any (Ocyan 31/12) : l'adresse du serveur Prefect vient du catalogue Nomad
      # (nomadService), jamais codée en dur : autoroute directe vers le serveur où qu'il soit, aucun
      # appareil exclu. Remplace le tunnel autossh prefect-vers-tour (double-saut) par le maillage direct.
      template {
        destination = "secrets/prefect-api.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        PREFECT_API_URL=http://{{ range nomadService "prefect-server" }}{{ .Address }}:{{ .Port }}{{ end }}/api
        EOT
      }

      config {
        command = "/home/godadmin/.local/bin/prefect"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "${meta.prefect_file}", "--work-queue", "commun",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      # Les flux de type process tournent dans le cgroup de cette tâche : sa limite mémoire est aussi la leur (comme le
      # groupe linux). 30/12 00:15Z, flux tué par le noyau à 300 Mo (issue #763). Réserve inchangée ; memory_max, plafond
      # dur, laisse un flux monter à 1 Go.
      resources {
        cpu        = 100
        memory     = 300
        memory_max = 1024
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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

  group "windows" {
    # contrainte : matériel : le pilote raw_exec lance prefect.exe, binaire Windows du portable.
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "windows"
    }

    # Coupure courte du chef Nomad (issue #796) : le worker et son flux en cours restent en place, au lieu d'être
    # remplacés après un seul battement manqué (30/12 18:16Z, flux appels-repetes tué).
    disconnect {
      lost_after = "10m"
      replace    = false
    }

    restart {
      attempts = 5
      interval = "10m"
      delay    = "30s"
      mode     = "delay"
    }

    task "prefect" {
      driver = "raw_exec"
      # Erreur connue nomad #13430 (docs/erreurs_connues/nomad.md, ligne 4) : sous Windows, le signal d'arrêt par défaut
      # n'est pas suivi ; contournement du mainteneur, SIGINT (envoyé en CTRL_BREAK au processus). Le worker s'arrête
      # alors proprement au drain (batterie) ou à une nouvelle version du job.
      kill_signal  = "SIGINT"
      kill_timeout = "60s"

      # Compte SYSTEM (celui de l'agent Nomad du portable) : son profil Prefect (rôle portable_windows) donne l'adresse
      # du serveur de la tour par le maillage et garde les résultats.
      # Git (MinGit) pour cloner le code des déploiements depuis le dépôt, TruffleHog pour le scan, posés par
      # portable_windows. Nomad n'interpole pas ${env["PATH"]} dans ce bloc (vérifié, Nomad 1.10.5) : chemin en entier.
      env {
        PATH               = "C:\\empire-ia\\outils\\mingit\\cmd;C:\\empire-ia\\uv\\prefect-3.9.8-paramiko-5.1.0\\bin;C:\\empire-ia\\uv\\bin;C:\\Windows\\System32;C:\\Windows;C:\\Windows\\System32\\Wbem;C:\\Windows\\System32\\WindowsPowerShell\\v1.0"
        EMPIRE_TRUFFLEHOG  = "C:\\empire-ia\\outils\\trufflehog\\trufflehog.exe"
        EMPIRE_GIT_DOSSIER = "C:\\empire-ia\\outils\\mingit\\cmd"
        PREFECT_RESULTS_PERSIST_BY_DEFAULT = "true"
        PREFECT_FLOWS_HEARTBEAT_FREQUENCY  = "60"
        EMPIRE_RESULTATS_HOTE              = "100.64.0.2"
        EMPIRE_RESULTATS_DOSSIER           = "/resultats"
        EMPIRE_RESULTATS_UTILISATEUR       = "prefect-resultats"
      }

      # Reprise : même clé que les groupes Linux, par l'environnement (voir le groupe linux).
      template {
        data        = <<-EOT
        {{- if nomadVarExists "nomad/jobs/prefect-worker" -}}{{- with nomadVar "nomad/jobs/prefect-worker" -}}
        EMPIRE_RESULTATS_CLE_B64={{ .cle_resultats.Value | base64Encode }}
        {{- end -}}{{- end }}
        EOT
        destination = "secrets/resultats.env"
        env         = true
        change_mode = "noop"
      }

      # Fin de la bascule du portable (19/12, Ocyan « je dis oui ») : la file du portable (meta.prefect_file) est au seul
      # worker Docker de son Ubuntu (groupe conteneur). Les deux l'écoutaient ; ses déploiements portaient des chemins
      # C:\ et chaque exécution prise par le conteneur plantait (Crashed, budget de prefect-flux-finis épuisé). Ce
      # worker garde commun et nomad, dont le code vient du dépôt (git_clone) : il calcule toujours sur le secteur.
      config {
        command = "C:\\empire-ia\\uv\\prefect-3.9.8-paramiko-5.1.0\\bin\\prefect.exe"
        args = ["worker", "start", "--pool", "eau", "--work-queue", "commun", "--work-queue", "nomad",
                "--name", "${meta.prefect_file}-nomad", "--type", "process", "--limit", "${meta.prefect_limite}"]
      }

      resources {
        cpu    = 100
        memory = 300
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit d'office son jeton signé par Nomad (identité
      # de charge « passerelle ») et les variables standard des SDK officiels, qui pointent vers la passerelle (variable
      # Nomad nomad/jobs, posée par le play « Jobs Nomad »). Le programme tombe dans la passerelle sans le savoir.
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
