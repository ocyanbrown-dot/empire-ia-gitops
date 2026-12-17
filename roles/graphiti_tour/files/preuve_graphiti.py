#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle graphiti_tour). Preuve de travail de Graphiti (charte, niveau 5).

Colle seulement : client MCP officiel (paquet mcp, celui de l'image du serveur), outils officiels de Graphiti
(clear_graph, add_memory, get_episodes, search_memory_facts), battement Gatus officiel (sonde externe).

Ce que la preuve montre, toutes les 6 h, dans un groupe à part (canari-graphiti, vidé au début de chaque passage) :
  1. un fait daté T1 est écrit : « Pivert travaille pour Alpha » ;
  2. un fait daté T2 le remplace : « Pivert a quitté Alpha, il travaille pour Beta » ;
  3. relu par le serveur MCP, le fait Alpha est marqué INVALIDE avec la date T2 (invalid_at, à un jour près),
     le fait Beta est valide (invalid_at vide), et la recherche temporelle (invalid_at_after) retrouve le fait Alpha.
Vert seulement si les trois tiennent. Le dernier relevé (une ligne JSON) part sur la sortie standard.

  preuve_graphiti.py --url http://100.64.0.2:8020/mcp/ --gatus URL --cle memoire_graphiti-preuve
  preuve_graphiti.py --tester    essai sans réseau des règles de jugement ; imprime PREUVE_GRAPHITI_OK
GATUS_TOKEN vient de l'environnement (fichier 0600 lu par l'unité systemd), jamais des arguments.
"""
import argparse
import asyncio
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

UN_JOUR = dt.timedelta(days=1)


def date_iso(v):
    """Date ISO-8601 du serveur -> datetime UTC (None si vide ou illisible)."""
    if not v:
        return None
    try:
        d = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def juger(faits, faits_temporels, t2):
    """Règles de la preuve. faits : search_memory_facts (sans filtre) ; faits_temporels : même recherche avec
    invalid_at_after=T1. Rend (vert, raison courte, détail)."""
    def texte(f):
        return str(f.get("fact") or f.get("name") or "").lower()
    alpha = [f for f in faits if "alpha" in texte(f)]
    beta = [f for f in faits if "beta" in texte(f) or "bêta" in texte(f)]
    alpha_invalide = [f for f in alpha if date_iso(f.get("invalid_at"))]
    detail = {"faits_alpha": len(alpha), "faits_beta": len(beta),
              "invalid_at_alpha": [f.get("invalid_at") for f in alpha_invalide]}
    if not alpha:
        return False, "fait-alpha-absent", detail
    if not alpha_invalide:
        return False, "fait-alpha-toujours-valide", detail
    bonne_date = [f for f in alpha_invalide if abs(date_iso(f["invalid_at"]) - t2) <= UN_JOUR]
    if not bonne_date:
        return False, "date-invalidite-fausse", detail
    if not [f for f in beta if not date_iso(f.get("invalid_at"))]:
        return False, "fait-beta-valide-absent", detail
    uuids = {f.get("uuid") for f in bonne_date}
    if not [f for f in faits_temporels if f.get("uuid") in uuids]:
        return False, "lecture-temporelle-vide", detail
    detail["date_invalidite"] = bonne_date[0]["invalid_at"]
    return True, "", detail


def contenu(res):
    """Résultat d'un outil MCP -> dict (sortie structurée, sinon le texte JSON)."""
    s = getattr(res, "structured_content", None) or getattr(res, "structuredContent", None)
    if isinstance(s, dict):
        return s.get("result", s) if isinstance(s.get("result"), dict) else s
    for c in getattr(res, "content", None) or []:
        t = getattr(c, "text", None)
        if t:
            try:
                return json.loads(t)
            except ValueError:
                return {"error": t[:200]}
    return {}


async def passage(url, groupe, attente):
    from mcp import Client  # paquet officiel mcp (modelcontextprotocol/python-sdk), présent dans l'image du serveur
    maintenant = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    t1 = (maintenant - 2 * UN_JOUR).replace(hour=12, minute=0, second=0)
    t2 = (maintenant - UN_JOUR).replace(hour=12, minute=0, second=0)
    async with Client(url, read_timeout_seconds=120) as c:
        async def outil(nom, **args):
            r = contenu(await c.call_tool(nom, args))
            if r.get("error"):
                raise RuntimeError("%s : %s" % (nom, str(r["error"])[:150]))
            return r
        # Seul le groupe du canari est vidé, jamais un autre.
        await outil("clear_graph", group_ids=[groupe])
        await outil("add_memory", name="canari-1", group_id=groupe, reference_time=t1.isoformat(),
                    source_description="canari de preuve du rôle graphiti_tour",
                    episode_body="Le %s, Pivert, le canari d'essai, travaille pour l'entreprise Alpha." % t1.strftime("%d/%m/%Y"))
        await outil("add_memory", name="canari-2", group_id=groupe, reference_time=t2.isoformat(),
                    source_description="canari de preuve du rôle graphiti_tour",
                    episode_body=("Le %s, Pivert a quitté l'entreprise Alpha. Depuis ce jour, Pivert travaille pour "
                                  "l'entreprise Beta et ne travaille plus pour Alpha." % t2.strftime("%d/%m/%Y")))
        fin = time.monotonic() + attente
        vert, raison, detail = False, "episodes-non-traites", {}
        while time.monotonic() < fin:
            await asyncio.sleep(20)
            eps = (await outil("get_episodes", group_ids=[groupe], max_episodes=5)).get("episodes") or []
            if len(eps) < 2:
                continue
            faits = (await outil("search_memory_facts", query="Pivert travaille pour Alpha ou Beta",
                                 group_ids=[groupe], max_facts=20)).get("facts") or []
            temporels = (await outil("search_memory_facts", query="Pivert travaille pour Alpha", group_ids=[groupe],
                                     max_facts=20, invalid_at_after=t1.isoformat())).get("facts") or []
            vert, raison, detail = juger(faits, temporels, t2)
            if vert:
                break
        detail.update({"t1": t1.isoformat(), "t2": t2.isoformat()})
        return vert, raison, detail


def pousser(gatus, cle, vert, raison):
    jeton = os.environ.get("GATUS_TOKEN", "")
    if not (gatus and jeton):
        return "jeton Gatus absent : battement non envoyé"
    q = urllib.parse.urlencode({"success": "true" if vert else "false", "error": raison})
    rq = urllib.request.Request("%s/api/v1/endpoints/%s/external?%s" % (gatus.rstrip("/"), cle, q), method="POST",
                                headers={"Authorization": "Bearer " + jeton})
    try:
        urllib.request.urlopen(rq, timeout=10).read()
        return "battement envoyé"
    except Exception as x:  # noqa: BLE001 (le relevé est écrit même si Gatus ne répond pas)
        return "Gatus injoignable (%s)" % type(x).__name__


def tester():
    t2 = dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)
    a = {"uuid": "a", "fact": "Pivert travaille pour Alpha", "invalid_at": "2026-12-16T12:00:00Z"}
    b = {"uuid": "b", "fact": "Pivert travaille pour Beta", "invalid_at": None}
    cas = [
        (([a, b], [a]), (True, "")),
        (([dict(a, invalid_at=None), b], []), (False, "fait-alpha-toujours-valide")),
        (([dict(a, invalid_at="2026-12-10T00:00:00+00:00"), b], [a]), (False, "date-invalidite-fausse")),
        (([a], [a]), (False, "fait-beta-valide-absent")),
        (([b], []), (False, "fait-alpha-absent")),
        (([a, b], []), (False, "lecture-temporelle-vide")),
        (([dict(a, invalid_at="2026-12-17T01:00:00"), b], [a]), (True, "")),
    ]
    for (faits, temp), attendu in cas:
        vert, raison, _ = juger(faits, temp, t2)
        assert (vert, raison) == attendu, ((vert, raison), attendu)
    print("PREUVE_GRAPHITI_OK")
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url")
    p.add_argument("--groupe", default="canari-graphiti")
    p.add_argument("--attente", type=int, default=1500)
    p.add_argument("--gatus", default="")
    p.add_argument("--cle", default="memoire_graphiti-preuve")
    p.add_argument("--tester", action="store_true")
    a = p.parse_args()
    if a.tester:
        return tester()
    try:
        vert, raison, detail = asyncio.run(passage(a.url, a.groupe, a.attente))
    except Exception as x:  # noqa: BLE001 (toute panne = preuve rouge, avec sa raison)
        while isinstance(x, BaseExceptionGroup) and x.exceptions:  # anyio enveloppe la vraie cause
            x = x.exceptions[0]
        vert, raison, detail = False, ("erreur-" + type(x).__name__)[:60], {"message": str(x)[:300]}
    envoi = pousser(a.gatus, a.cle, vert, raison)
    print(json.dumps({"quand": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "vert": vert,
                      "raison": raison, "detail": detail, "gatus": envoi}, ensure_ascii=False))
    return 0 if vert else 1


if __name__ == "__main__":
    sys.exit(main())
