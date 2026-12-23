# Codification : Docker + CNI sur les quatre portables Ubuntu (group_vars/portables_ubuntu.yml)

Sert le FOCUS point 3 ([F-03], l'eau : chaque machine porte sa part de capacité).

- `nomad_docker: true` posé dans `group_vars/portables_ubuntu.yml` (couvre empire-ia-portable1 à 4). Avant, seule la tour
  pouvait héberger un job en réseau bridge (point unique) ; les portables n'étaient pas éligibles faute de Docker et des
  plugins CNI.
- Reflète la pose faite en direct le 23/12 (docker-ce 29.10.2, dépôt apt officiel de Docker, plugins CNI officiels v1.6.2,
  réseau bridge prouvé par un conteneur réel sur chaque portable). Le rôle `nomad` gère désormais le démon Docker
  (daemon.json : journaux 3×10 Mo, cache de build 2 Go) ; la tâche CNI suit, gatée sur la présence de dockerd.
- Les portables Ubuntu restent sur secteur pour calculer (ConditionACPower, inchangé) et plafond CPU 90 % ([F-18], inchangé).
