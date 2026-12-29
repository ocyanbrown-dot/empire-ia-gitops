### eau_top : le relevé du swap passe de 12 fois par heure à 1

- FOCUS point 3. swap_cause.py relit 3 jours de journaux atop : 14 à 15 s de CPU par passage sur le VPS, soit environ
  30 points de CPU pendant 25 s toutes les 5 min, en plein dépassement du plafond de 55 % le 29/12. Son rapport n'a
  qu'une ligne par demi-heure : un passage par heure suffit. Test pytest rouge avant, vert après. Refs #254.
