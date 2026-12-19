## 19/12 22:00Z : session eau, canaris Nomad refusés par Docker (quota CFS < 1 ms) + prefect.yaml lisible avec un chemin Windows (FOCUS point 4)

- Cause lue (alloc c85ca15d, portable_linux, 21:07Z) : « CPU cfs quota can not be less than 1ms (i.e. 1000) ». Nomad 2.1.1
  (drivers/docker/driver.go) calcule CPUQuota = int(cpu / cpu.totalcompute × 100 000) × cœurs : à 20 MHz, 665 µs sur
  portable_linux, 552 µs sur la tour. canari-nomad (fiche 42), canari-relance (116) et canari-autoscaler (228) passent à
  50 MHz (≥ 1 ms sur chaque client, marge pour un cœur à 5 GHz). Test : tests/test_nomad_plafonds.py (quota par client).
- roles/production_flux/templates/prefect.yaml.j2 : `directory: {{ production_flux_dossier | to_json }}` (un chemin
  Windows cassait le YAML : « while scanning a double-quoted scalar »). Test : tests/test_reel_planifie_par_prefect.py.
