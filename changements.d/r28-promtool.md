## 21/12 01:05Z : coordination, promtool limité à la vraie version de Sloth (FOCUS point 6)

R-28 : toucher roles/verite/defaults/main.yml (listes de modules) faisait regénérer et retester les 51 SLO (477 s sur la PR 647). Tous les SLO ne repassent plus que si sloth_version change entre la base et la tête.
