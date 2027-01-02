### TruffleHog : les venvs de ~/empire-ia sortent du passage de nuit (FOCUS point 3)

- 01/01 : le passage de 09:15Z a monté le VPS à 93 % de CPU (plafond 55 %), 10 des 24 minutes hors plafond sur 6 h. Il a
  été évincé à 09:23Z avant sa fin. 18 des 26 Go de `~/empire-ia` sont des venvs (`vole/_venvs`). Refs #890, #17.
- `/_venvs/` ajouté à `exclusions.txt`. Contrepartie : un secret écrit dans un venv n'est plus cherché par TruffleHog.
- Gain non mesuré avant le prochain passage (02/01, 04:15 Toronto). `raw_exec` reste sans plafond dur de CPU.
- Preuve : tests/test_trufflehog_sans_venvs.py (venvs écartés, `/etc`, `~/.config` et `vole/` toujours lus).
