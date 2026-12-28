## 27/12 9:45 PM ET : session langfuse-nomad, claude-rc protégé — dossier temporaire en vrai dossier NFS (FOCUS point 3)

Refs #656, registre 5. Le correctif du 26/12 (ec129cd) ne vivait qu'en local : main gardait encore le lien
/tmp/claude-$(id -u) vers ~/.cache/claude-tmp (répartiteur #661), que Claude Code 2.1.337 refuse comme dossier
temporaire (sortie en code 0, job mort, Nomad ne relance pas). Un déploiement depuis main aurait recassé l'hôte
des sessions. La version 12 (soumise le 26/12 13:08 ET) tourne déjà avec le correctif : cette PR le remet sur
main, sans redéploiement.

- nomad/jobs/claude-rc.nomad.hcl : CLAUDE_CODE_TMPDIR="$HOME/travail/claude-tmp", un vrai dossier 0700 sous
  ~/travail (NFSv4, partagé entre machines par le répartiteur #661), créé par install -d ; le lien
  /tmp/claude-<uid> n'est plus posé comme dossier temporaire.
- docs/erreurs_connues/claude_rc.md : panne du 26/12 ajoutée à la base vivante (Known Error Database, ITIL 4, [R-15]).
- tests/test_claude_rc_nomad.py::test_tmpdir_vrai_dossier_nfs_pas_un_lien : rouge sur main (le lien), vert sur la tête.
