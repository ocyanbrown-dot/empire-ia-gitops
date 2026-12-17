#!/bin/bash
# Relevé Gatus et ntfy, noms seulement (aucune valeur de variable, aucun secret).
set +e
for c in $(docker ps -a --format '{{.Names}}' | grep -iE 'gatus|ntfy'); do
  echo "== $c"
  docker inspect "$c" --format 'image={{.Config.Image}} etat={{.State.Status}} redemarrage={{.HostConfig.RestartPolicy.Name}}'
  docker inspect "$c" --format '{{range .Mounts}}montage={{.Source}} -> {{.Destination}}{{println}}{{end}}'
  docker inspect "$c" --format '{{range .Config.Env}}{{println .}}{{end}}' | cut -d= -f1 | sed 's/^/variable=/'
  docker inspect "$c" --format '{{index .Config.Labels "com.docker.compose.project.config_files"}}' | sed 's/^/compose=/'
  docker inspect "$c" --format '{{range $k, $v := .NetworkSettings.Networks}}reseau={{$k}} {{$v.IPAddress}}{{println}}{{end}}'
done
N=$(docker ps --format '{{.Names}}' | grep -ixm1 ntfy)
if [ -n "$N" ]; then
  echo "== ntfy : réglages d'accès (sans valeurs secrètes)"
  docker exec "$N" sh -c 'grep -E "^(auth-file|auth-default-access|base-url|enable-login|upstream-base-url)" /etc/ntfy/server.yml 2>/dev/null'
  docker exec "$N" ntfy token list 2>&1 | grep -c 'tk_' | sed 's/^/jetons_existants=/'
  docker exec "$N" ntfy user list 2>&1 | grep -oE '^user [^ ]+ \(role: [a-z]+' | sed 's/^/utilisateur : /'
fi
for u in $(systemctl --user list-unit-files --no-legend 'gatus*' 'ntfy*' 2>/dev/null | cut -d' ' -f1); do
  echo "== unité $u : $(systemctl --user is-active "$u")"
  systemctl --user show "$u" -p ExecStart -p EnvironmentFiles -p WorkingDirectory | cut -c1-300
done
grep -oE '^[A-Z_]+=' "$HOME"/.config/empire/ntfy.env 2>/dev/null | sed 's/^/ntfy.env : /'
