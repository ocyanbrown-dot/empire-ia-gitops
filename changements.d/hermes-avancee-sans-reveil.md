## 30/12 06:50Z : verite, le préavis d'avancée ne réveille plus Hermes (FOCUS point 2)

Mesuré dans Prometheus à 06:45Z : `AucuneAvanceeVaArriver` s'est allumée environ 9 fois en 7 jours. À 06:37Z, elle a
réveillé Hermes sans panne : le dernier commit de main était appliqué, rien n'attendait. Elle a aussi renvoyé comme nouveau
le ticket `SloBudgetEauVpsSous55`, en feu depuis le 29/12 04:39Z. Or `hermes-gateway`, traitement des alertes compris, est
le plus gros service relevé pendant plusieurs pointes de CPU du VPS (#17, #254).

Le préavis part sur ntfy seulement ; `AucuneAvanceeDepuis1h`, 15 min plus tard, réveille toujours Hermes. Le ticket du VPS a
son propre groupe ; la page reste dans le groupe commun. Test : tests/test_alertes_avancee_sans_reveil.py. Refs #724.
