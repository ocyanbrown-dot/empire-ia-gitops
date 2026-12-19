### Pièces maison : l'inventaire voit vole/ et /opt/porte, chaque pièce qui tourne a son remplaçant officiel

- FOCUS point 5 (zéro maison, jamais retiré sans suite). Issue #19. Ocyan 19/12 05:57Z : « le 6e, ça va être dédié au
  homemade ».
- Le rôle inventaire_maison lit aussi ~/empire-ia/vole (deux niveaux, dépôts officiels copiés et venvs écartés) et
  /opt/porte : routeur_semantique.py, les pointer.sh des lots, generer_masque.py et porte_proxy.py tournaient sans
  être comptés (trou écrit au plan, section 12).
- docs/PIECES_MAISON.md : routeur_semantique.py va à vLLM Semantic Router (registre 306, décidé) et non plus à
  claude-code-router ; eau_cause.py à cAdvisor (oui d'Ocyan 19/12 06:14Z, règle de la PR #288) : systemd_exporter ne collecte plus
  ce CPU depuis 0.6.0 et process-exporter regroupe par nom de processus (vérifié dans leur code le 19/12).
- Rien n'est arrêté ni retiré par cette PR.
