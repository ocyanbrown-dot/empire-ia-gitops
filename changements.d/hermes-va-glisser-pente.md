### Hermes : GitopsCommitVaGlisser exige une pente positive (FOCUS point 6, #686)

- roles/verite/templates/regles_verite.yml.j2 : l'alerte demande aussi deriv() > 0 sur la même fenêtre de 6 h. Le 29/12 à 22:48Z, elle disait
  que le délai montait alors qu'il descendait (767 s, 328 s, puis 253 s) : predict_linear donnait 453 s avec une pente de -0,0135 s/s.
- Test promtool commit_va_glisser.yml : rouge avec l'ancienne règle, vert avec la nouvelle ; une vraie hausse alerte toujours.
