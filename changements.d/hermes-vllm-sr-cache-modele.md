# vllm-sr : son modèle ne reste plus sur le disque après chaque remplacement

FOCUS point 3. Refs #826. Le runtime du routeur ne lit pas `HF_HUB_CACHE` mais `VLLM_SRUN_CACHE_DIR`, que l'image v0.5.0
règle dans un volume Docker anonyme (`/app/models`). Chaque remplacement laissait 1,5 Go ; 8 volumes orphelins, 12,2 Go, relevés sur la tour
le 31/12. `VLLM_SRUN_CACHE_DIR` pointe maintenant vers le disque de l'allocation, que Nomad efface avec elle. Les 8 volumes
déjà là restent à supprimer (oui d'Ocyan attendu). Test : `tests/test_vllm_sr_cache_modele.py`.
