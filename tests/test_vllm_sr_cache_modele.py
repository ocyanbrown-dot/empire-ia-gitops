"""vllm-sr (module 306) range son modèle dans le disque de l'allocation, que Nomad efface avec elle. Issue #826 : le
runtime du routeur ne lit que VLLM_SRUN_CACHE_DIR, que l'image v0.5.0 règle sur /app/models/model-runtime, dans un VOLUME
anonyme (tools/docker/Dockerfile.extproc). Chaque remplacement laissait 1,5 Go : 8 volumes, 12,2 Go sur la tour le 31/12.
Rouge sur main : seule HF_HUB_CACHE est réglée."""
import os
import re

from conftest import RACINE


def test_le_cache_du_runtime_va_dans_l_allocation():
    with open(os.path.join(RACINE, "nomad", "jobs", "vllm-sr.nomad.hcl"), encoding="utf-8") as f:
        t = f.read()
    assert re.search(r'(?m)^\s*VLLM_SRUN_CACHE_DIR\s*=\s*"\$\{NOMAD_ALLOC_DIR\}/data/', t)
