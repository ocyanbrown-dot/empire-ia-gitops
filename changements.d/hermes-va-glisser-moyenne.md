### Hermes : GitopsCommitVaGlisser se tait quand le délai vient de baisser (FOCUS point 6, #686)

- roles/verite/templates/regles_verite.yml.j2 : l'alerte demande aussi un délai au-dessus de sa moyenne sur 6 h. Le 31/12 à 14:50Z, elle disait
  que le délai montait alors qu'il venait de passer de 606 s à 242 s : les commits lents d'avant gardaient la pente sur 6 h positive.
- Test promtool commit_va_glisser.yml : rouge avec l'ancienne règle, vert avec la nouvelle ; une vraie hausse alerte toujours.
