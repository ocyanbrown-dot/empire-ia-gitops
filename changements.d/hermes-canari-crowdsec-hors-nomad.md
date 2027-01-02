### Hermes : ServiceHorsNomad ignore empire-crowdsec-canari (FOCUS point 6, #667, #1105)

- roles/verite/templates/regles_verite.yml.j2 : empire-crowdsec-canari ajouté aux exclusions. Exception déjà déclarée dans
  ci/regles/hors_nomad_exceptions.txt, que la règle ne lit pas. L'agent, le videur et hubupdate restent signalés (#1105).
- Test promtool service_hors_nomad.yml : rouge sans l'exclusion, vert avec.
