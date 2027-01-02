# Erreurs connues — rôle gitops_racine (réconciliation root)

## Panne silencieuse du 19/12 au 31/12 : minuterie désactivée à la main, morte 11 jours
- Symptôme : `racine-tour` rouge dans Gatus, module #354 coincé à niveau 1, des commits root non appliqués sur la
  tour. `empire-gitops-racine.timer` = `disabled` + `inactive (dead)`, dernier passage 2026-12-20.
- Cause : la minuterie avait été désactivée à la main (« les minuteurs nous faisaient chier »). Rien ne la
  rallumait : le rôle est root-tagué, donc seul le passage root l'applique, mais c'est justement la minuterie
  désactivée qui lance ce passage (chicken-and-egg). Le réconciliateur USER (#16) n'a pas sudo.
- Correctif (31/12) :
  1. **Upholds (officiel, systemd >= 249)** : un drop-in `multi-user.target.d/10-empire-gitops-racine.conf` avec
     `Upholds=empire-gitops-racine.timer`. `multi-user.target` étant toujours actif, une désactivation/un arrêt
     manuel est défait tout seul. Seul `systemctl mask` le contournerait encore (noté ici exprès).
  2. **La pause passe par un fichier-marqueur**, plus par une désactivation : `gitops_racine_auto: false` pose
     `/etc/empire-ia/gitops-racine.pause` (var `gitops_racine_pause_marqueur`) ; le script, s'il le voit, envoie un
     battement vert puis sort sans rien appliquer. La minuterie reste active.
  3. (PR suivante) SLO Sloth sur la fraîcheur du passage root → PAGE si une machine décroche.

## Pour mettre un hôte en pause proprement
- Mettre `gitops_racine_auto: false` (host_vars) et laisser le dépôt s'appliquer : le marqueur est posé, l'hôte
  no-ope en restant vert. NE PAS faire `systemctl disable`/`stop` : Upholds le défait dans la minute (c'est voulu).
- Reprendre : remettre `gitops_racine_auto: true` ; le marqueur est retiré au prochain passage.

## Rappels
- Le script ne fait qu'un `git fetch` par minute et sort en no-op quand rien n'a bougé (« rien de neuf ») :
  c'est voulu, pas une panne. Il applique dès que `valide` bouge, et un passage complet toutes les 6 h.
- Le battement racine passe par un push Gatus (`/api/v1/endpoints/gitops_racine-<hôte>/external`), pas par un
  textfile node_exporter comme le réconciliateur USER (#16, slo/ansible-pull.yaml).
