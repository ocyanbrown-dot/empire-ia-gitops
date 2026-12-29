# healthchecks (#346) — bootstrap hors-Git et pannes connues

Le veilleur `healthchecks` (dead-man's-switch auto-hébergé) tourne sur la tour (job `nomad/jobs/healthchecks.nomad.hcl`).
Son canari (`nomad/jobs/canari-healthchecks.nomad.hcl`) prouve de bout en bout « silence → down → alerte ». Deux secrets
et un état applicatif restent **hors du dépôt public** : ils se posent une seule fois, à la main, après le premier
déploiement. Rien de secret n'est jamais commité.

## Faits vérifiés en direct (image `healthchecks/healthchecks@sha256:b9bbb91f…`, 29/12)

- `gunicorn` écoute **0.0.0.0:8000 FIXE** (la variable `PORT` est ignorée par `run.sh`). Le job mappe l'hôte **8114 → 8000**
  (bridge CNI ; 8000 de l'hôte-tour est pris par honcho). Santé : `GET /health` → 200.
- `run.sh` lance en tâche de fond `manage.py sendalerts` **et** `sendreports` : l'envoi d'alertes tourne dans le conteneur.
- `DB=sqlite` seul plante (« unable to open database file ») : il faut `DB_NAME=/data/hc.sqlite` sur le volume nommé
  `empire_healthchecks_donnees`.
- Clé API : `X-Api-Key` doit faire **exactement 32 caractères**. `proj.set_api_key()` **retourne** le plaintext
  `hcw_`+token (32 c) et **stocke un hash** (73 c) dans `proj.api_key` : capturer le **retour**, pas `proj.api_key`.
- Création d'un check par l'API : `timeout`/`grace` en **secondes**, minimum **60 s** (30 refusé). Pour un timeout court,
  créer le check dans le shell Django. Ping = URL **publique** `…/ping/<code>` (aucune clé).

## 1. Poser `SECRET_KEY` (clé Django) — variable Nomad `nomad/jobs/healthchecks`

```bash
# sur la tour, depuis un fichier 0600 jamais commité (ex. ~/.config/empire/healthchecks.env : SECRET_KEY=...)
export NOMAD_ADDR=http://100.64.0.2:4646
. ~/.config/empire/healthchecks.env
env -u NOMAD_TOKEN nomad var put nomad/jobs/healthchecks SECRET_KEY="$SECRET_KEY"
```

Tant que la variable est absente, le gabarit du job reste vide → healthchecks refuse de démarrer (sûr).

## 2. Bootstrap applicatif (projet, clé API, checks, canal webhook) — une fois, après le premier démarrage

Le `-i` de `docker exec` est **obligatoire** (sinon le heredoc n'est pas lu). `<alloc>` = l'allocation du job healthchecks.

```bash
cid=$(docker ps --filter name=healthchecks --format '{{.ID}}' | head -1)
docker exec -i "$cid" python3 manage.py shell <<'PY'
import json
from django.contrib.auth.models import User
from hc.accounts.models import Profile
from hc.api.models import Check, Channel

u,_ = User.objects.get_or_create(username="empire", defaults={"email":"empire@local"})
Profile.objects.for_user(u)
from hc.accounts.models import Project
proj,_ = Project.objects.get_or_create(owner=u, defaults={"name":"Empire"})

# Clé API : capturer le RETOUR (32 c, hcw_...), pas proj.api_key
key = proj.set_api_key("api_key"); proj.save()

# Checks du canari : timeout 60 s + grace 60 s => down vers 2 min de silence
import datetime as dt
silence,_ = Check.objects.get_or_create(project=proj, name="canari-silence",
    defaults={"timeout": dt.timedelta(minutes=1), "grace": dt.timedelta(minutes=1)})
alerte,_  = Check.objects.get_or_create(project=proj, name="canari-alerte",
    defaults={"timeout": dt.timedelta(hours=24), "grace": dt.timedelta(hours=1)})

# Canal webhook : quand canari-silence passe à down, pinguer l'URL publique de canari-alerte
# => canari-alerte n'est pingué QUE si l'alerte part réellement (preuve observable par le canari).
url_alerte = "http://100.64.0.2:8114/ping/%s" % alerte.code
spec = {"method_down":"GET","url_down":url_alerte,"body_down":"","headers_down":{},
        "method_up":"GET","url_up":"","body_up":"","headers_up":{}}
ch,_ = Channel.objects.get_or_create(project=proj, kind="webhook", defaults={"value": json.dumps(spec)})
ch.value = json.dumps(spec); ch.save()
ch.checks.add(silence)   # le canal n'alerte que sur canari-silence

print("API_KEY=%s" % key)
print("SILENCE_PING=http://100.64.0.2:8114/ping/%s" % silence.code)
PY
```

Puis poser la clé API lue (`API_KEY=…`) pour le canari :

```bash
env -u NOMAD_TOKEN nomad var put nomad/jobs/canari-healthchecks api_key="<hcw_... 32 c>"
```

## 3. Checks de production (le vrai métier, à ajouter quand on veut l'alerte réelle)

Créer des checks `gatus`, `relais`, `ntfy` (API ou shell), pingés à cadence fixe par ces services, et un canal webhook
vers ntfy/relais. Le canari (#346) ne dépend pas d'eux : il prouve le mécanisme avec ses deux checks dédiés.

## Pannes connues

- `{"error":"missing api key"}` 401 : la clé envoyée ne fait pas 32 c (souvent un saut de ligne, ou le hash au lieu du
  retour de `set_api_key`). Le canari fait `tr -d '[:space:]'` sur le fichier de clé.
- `empire_healthchecks_canari_ok` absent de Prometheus : le job `canari-healthchecks` n'a pas encore tourné (il écrit
  `/var/lib/prometheus/node-exporter/healthchecks_canari.prom` sur la tour), ou la clé API `nomad/jobs/canari-healthchecks`
  n'est pas posée.
- canari à 0 : soit `sendalerts` ne tourne pas (vérifier les logs du conteneur), soit `canari-silence` n'est pas passé à
  down (timeout/grace trop longs), soit le canal webhook ne pointe pas sur le ping de `canari-alerte`.
