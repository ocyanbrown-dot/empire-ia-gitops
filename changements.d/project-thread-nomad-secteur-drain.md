## 22/12 22:51Z : nomad, portables serveurs restent allumés sur batterie, seuls les jobs sont vidés (FOCUS point 3)

[R-29] Les portables 1 à 3 sont serveurs Nomad (votants Raft). Le rôle `nomad` posait `ConditionACPower=true` sur
`nomad.service` ET une règle udev « `systemctl stop nomad` » au débranchement : un portable passé sur batterie quittait
le cluster, et autopilot (`CleanupDeadServers=true`, `MinQuorum=0`, lus au live le 22/12) finissait par le retirer du
quorum — c'est la cause de la coupure de 3 h 18 ET du 20/12 (cluster sans chef, [R-29]). Le leader courant est
justement un portable (portable3).

Désormais l'agent reste allumé sur batterie (le votant Raft ne tombe plus) ; seuls les jobs du CLIENT sont vidés par
`nomad node drain -self -enable` (délai 15 min, `nomad_pause_delai`), rétabli par `-disable` au rebranchement — comme
[R-18] le fait déjà sur le portable Windows. Deux services systemd oneshot (`empire-nomad-batterie`,
`empire-nomad-secteur`) portent le drain, déclenchés par la règle udev au changement d'alimentation et tirés au boot
par `WantedBy`, où `ConditionACPower` ne laisse tourner que celui de l'état courant. `-address` vise le maillage
(`nomad_adresse_locale`) car l'API de Nomad n'écoute pas sur 127.0.0.1 (docs/erreurs_connues/nomad.md).

Réversible : `state: absent` au revert recrée l'ancien comportement ; aucun redémarrage de l'agent au passage
(`ConditionACPower` ne pèse qu'au démarrage de l'unité). Appliqué une machine à la fois, les 5 votants vérifiés entre
chaque.
