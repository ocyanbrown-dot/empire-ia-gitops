## 31/12 19:20Z : les canaris librosa et auto-subtitle tiennent sur la tour (FOCUS points 2 et 6)

- `canari-librosa` et `canari-autosub` réservaient 500 MHz. La tour, seule machine permise, en a eu 138 à 488 de libres
  de 16:43Z à 19:13Z : leurs passages de 17:41Z et 17:17Z sont restés en file, et `slo-librosa` et `slo-auto-subtitle`
  ont perdu leur mesure. Part ramenée à 100 MHz (réservation, pas un plafond), mémoire inchangée.
- Même cause que `canari-montage-mpt` (#1012).
- Test : tests/test_canaris_audio_part.py. Refs #706.
