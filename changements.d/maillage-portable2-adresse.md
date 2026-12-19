### Maillage : portable2 joint par host_vars, jamais par -e ansible_host (Refs #610)

- FOCUS point 3 (l'eau : portable2 devient client Nomad) et point 6.
- Poussée maillage --limit empire-ia-portable2 du 19/12 22:52Z en échec, « File not found headscale_preauth.key » :
  la commande donnait ansible_host (192.168.0.98) en variable de ligne de commande, qui s'impose aussi au VPS de la lecture déléguée de la clé ;
  le slurp a lu sur portable2. Adresse du réseau local (Wi-Fi, 192.168.0.98) dans host_vars/empire-ia-portable2.yml ; portable3 de même (Wi-Fi, 192.168.0.214, 22:57Z).
- Garde de classe [R-20] connexion_jamais_en_extra_vars (ci/regles/regles.py) : aucune commande écrite dans le dépôt
  ne passe ansible_host, ansible_user ou ansible_port par -e. Ligne CAPA et base d'erreurs connues.
- Preuve rouge puis vert : tests/test_headscale_porte_publique.py::test_connexion_jamais_en_extra_vars (rouge sur main,
  KeyError ; vert sur la tête).
