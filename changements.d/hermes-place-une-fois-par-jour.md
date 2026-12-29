### portable_windows : le relevé de place du disque C ne bloque plus chaque passage

- FOCUS point 4. Le relevé (robocopy sur tout C: et DISM) tournait à chaque passage de la tour et tenait son verrou de
  12 à 15 min (856 à 885 s sur 4 passages du 29/12) : aucun commit appliqué sous 6 min, `slo-ansible-pull` rouge. Il se
  fait maintenant au plus une fois par 24 h, abouti ou non. Test pytest rouge avant, vert après. Refs #876.
