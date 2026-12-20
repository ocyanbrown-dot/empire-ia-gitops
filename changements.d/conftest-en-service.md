- Module 158 Conftest vers PROBATION EN SERVICE (issue #397, FOCUS point 4) : la CI refuse toute option à OFF absente de
  la colonne « Options décidées OFF par Ocyan » (Ocyan 16/12 21:45, 19/12 19:28 heure de Toronto « tout est activé sauf
  les fonctionnalités que j'ai vraiment dit qu'on gardait à off »). policy/options/decide_off.yaml est tiré de la
  colonne par outils/options_off.py (rouge s'il diffère) ; les options lues sont les lignes OFF des cartes
  docs/fonctionnalites ([R-17]) et les interrupteurs à false de la config des modules. Cliquet choisi par Ocyan le
  19/12 : les 26 OFF non décidés trouvés à la pose sont dans policy/options/dette_off.yaml, qui ne peut que rétrécir.
  Ligne 278 (Scrapling) : mode anti-robot décidé OFF (« OUI » d'Ocyan du 16/12 01:25 au lot 6). Canari : job Nomad
  canari-conftest (toutes les 6 h) qui rejoue deux témoins fautifs contre main, battement Gatus conftest-temoin ;
  objectif de Sloth conftest-travail (slo/conftest.yaml). Erreurs connues : docs/erreurs_connues/conftest.md (#387, #1164).
