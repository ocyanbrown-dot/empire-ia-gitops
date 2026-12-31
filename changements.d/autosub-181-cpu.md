- Module 181 (auto-subtitle) — right-size de la sonde canari-autosub : réservation CPU 1000 → 500 (FOCUS point 6).
  La tour est pleine en réservation ; à 1000 l'allocation périodique restait `pending` (cpu exhausted) et ne battait
  jamais. La transcription Whisper tiny int8 d'un extrait de 11 s dure ~1,5 s et la réservation est burstable (aucun
  cpu_hard_limit), donc 500 suffit et place — même taille que la sonde canari-librosa, qui place déjà sur la tour.
