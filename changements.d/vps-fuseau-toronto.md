### Fuseau America/Toronto gardé par GitOps sur le VPS (#644)

- FOCUS point 3 (les machines de l'eau lisent la même heure qu'Ocyan).
- Ocyan 20/12 01:40Z : « je dis oui au fuseau dans les rôles du VPS ». Le VPS était déjà America/Toronto, posé à la main ;
  le play « VPS, fuseau d'Ocyan » (tags root et reglages_appareil) le pose depuis fuseau_systeme avec
  community.general.timezone, pour qu'un VPS réinstallé revienne seul à son heure. Poussé le 20/12 01:46Z, limité au
  VPS : 1er passage changed=1 (fichiers du fuseau réalignés), passage suivant ok sans changement.
- Preuve rouge puis vert : tests/test_fuseau_systeme.py::test_fuseau_pose_sur_le_vps (rouge sur main, vert sur la tête).
