## 31/12 : #354 réconciliation root — fin de la panne silencieuse (Upholds + pause par marqueur) (FOCUS point 6)

La réconciliation root de la tour était morte 11 jours (19/12 → 31/12) : sa minuterie avait été désactivée à la
main, et rien ne pouvait la rallumer (le rôle est root-tagué, donc seul le passage root l'applique — mais c'est la
minuterie désactivée qui lance ce passage). Pendant ce temps aucun play root ne s'appliquait sur la tour : le
backbone qui met et garde les modules EN SERVICE (FOCUS point 6) tournait à l'arrêt, en silence.

- **Upholds (officiel, systemd ≥249 ; tour 259, VPS 255)** : un drop-in
  `multi-user.target.d/10-empire-gitops-racine.conf` porte `Upholds=empire-gitops-racine.timer`.
  `multi-user.target` étant toujours actif, une désactivation ou un arrêt manuel de la minuterie est défait tout
  seul dans la minute. La panne silencieuse devient impossible ; seul `systemctl mask` la contournerait encore
  (noté dans `erreurs_connues/gitops_racine.md`). Mécanisme officiel adopté, zéro colle maison pour ça.
- **La pause passe par un fichier-marqueur, plus par une désactivation** : `gitops_racine_auto: false` pose
  `/etc/empire-ia/gitops-racine.pause` (`gitops_racine_pause_marqueur`) ; le script, s'il le voit, envoie un
  battement Gatus vert puis sort sans rien appliquer. La minuterie reste active — une pause voulue ne peut plus se
  confondre avec une mort.
- **Activation inconditionnelle** : la minuterie est désormais toujours `enabled: true, state: started` (plus de
  `stopped` selon la pause, qui entrerait en conflit avec Upholds).
- **Test** : `tests/test_racine_pause_marqueur.py` — marqueur présent force `alerte true` (vert) + `fin "en pause"`
  + `exit 0` AVANT toute application (fragment du script rejoué en bash), son absence laisse atteindre
  l'application ; plus assertions sur le drop-in et la tâche d'activation.

Réversible : un drop-in systemd, un marqueur, une garde dans le script ; aucun service permanent, aucune donnée
touchée. La PR suivante ajoutera le SLO Sloth de fraîcheur du passage root (PAGE si une machine décroche), qui
promeut #354 vers EN SERVICE.
