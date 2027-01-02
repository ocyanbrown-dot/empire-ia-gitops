# Image maison du serveur MCP Instagram (module 229). Wrapper MINCE et auditable sur l'API officielle Meta Graph +
# SDK MCP OFFICIEL (paquet « mcp », modelcontextprotocol/python-sdk). Aucun code tiers ne tient les jetons « argent ».
# Construite et poussée au registre HTTP de la tour (127.0.0.1:5000) par nomad/jobs/instagram-mcp-image.nomad.hcl ;
# le contexte de build (ce Dockerfile, requirements.txt, instagram_mcp_serveur.py) est rendu depuis la variable Nomad
# nomad/jobs/instagram-mcp-image (taches/instagram_mcp_image.yml), jamais de secret dedans.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY instagram_mcp_serveur.py /app/serveur.py

# Usager non-root.
RUN useradd --uid 10001 --create-home app && chown -R app /app
USER app

# `--selftest` prouve le câblage hors ligne (serveur construit, outils enregistrés, requête Graph bâtie) ; sans argument,
# le serveur écoute en Streamable HTTP sur IG_MCP_HOST:NOMAD_PORT_mcp.
ENTRYPOINT ["python", "/app/serveur.py"]
