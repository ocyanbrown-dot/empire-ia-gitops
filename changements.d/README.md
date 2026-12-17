# Fragments du journal des changements (un fichier par branche)

Décidé le 17/12 19:21Z (coordination) : chaque PR écrivait son entrée en haut de CHANGEMENTS.md, donc chaque fusion
mettait toutes les autres PR en conflit et relançait 5 minutes de CI. Méthode des « news fragments » de towncrier
(twisted/towncrier) : chaque PR écrit SON fichier, personne ne touche au même endroit.

- Chaque PR ajoute ou modifie `changements.d/<branche sans « claude/ »>.md` (ex. `changements.d/project-thread-v5s5kt.md`).
- Contenu : la même entrée qu'avant, `## JJ/12 HH:MMZ : session, quoi (FOCUS point N)`, puis le quoi et le pourquoi.
  Une entrée d'intégration (fusion de travail déjà décrit) dit « intégration » dans son titre.
- CHANGEMENTS.md est figé : c'est l'historique jusqu'au 17/12 19:21Z. Une PR qui le modifie est refusée.
- La barrière « 0. Issue liée » vérifie : issue liée, CHANGEMENTS.md intact, un fragment ajouté qui cite « FOCUS point N ».
- Lire l'historique récent : `ls -t changements.d/` puis les fichiers, après CHANGEMENTS.md.
