#!/usr/bin/env python3
"""Pousse dans Graphiti partage (group_id=empire) les 3 verdicts d'eval de la megafusion 24/12.

Source de verite UNIQUE : outils/graphiti-decisions-eval.txt (JSON, tableau d'episodes).
Le client /home/godadmin/travail/relais/mcp_graphiti.py est un PROBE lecture seule ; ce runner
reprend le meme transport JSON-RPC MCP (streamable_http) et ajoute le mode ecriture add_memory.

NB ecriture Graphiti : depend de #364 (ingestion). add_memory met en FILE ("queued for processing").
La VRAIE preuve n'est pas le 202 de mise en file mais le roundtrip : --verify relit get_episodes +
search_memory_nodes et confirme que les 3 noeuds d'eval sont INGERES. Si #364 n'est pas repare,
les episodes resteront en file non drainee -> ne PAS maquiller : le verdict reste 'queued, non ingere'.

Usage :
  python3 push_eval_decisions.py --dry-run     # affiche les payloads, n'ecrit rien
  python3 push_eval_decisions.py               # pousse les 3 add_memory
  python3 push_eval_decisions.py --verify      # relit et prouve l'ingestion (roundtrip)
"""
import json, os, sys, urllib.request, urllib.error

BASE = os.environ.get("GRAPHITI_MCP", "http://100.64.0.2:8020/mcp")
HERE = os.path.dirname(os.path.abspath(__file__))
EPISODES_FILE = os.path.join(HERE, "graphiti-decisions-eval.txt")
GROUP = "empire"
_sid = None


def call(method, params=None, notify=False):
    global _sid
    body = {"jsonrpc": "2.0", "method": method}
    if not notify:
        body["id"] = 1
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(BASE, data=json.dumps(body).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    if _sid:
        req.add_header("Mcp-Session-Id", _sid)
    try:
        r = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        print(f"[{method}] HTTP {e.code}: {e.read()[:300]}")
        return None
    except Exception as e:
        print(f"[{method}] ERR {e}")
        return None
    got = r.headers.get("Mcp-Session-Id")
    if got:
        _sid = got
    raw = r.read().decode(errors="replace")
    if "event:" in raw or raw.startswith("data:"):
        for line in raw.splitlines():
            if line.startswith("data:"):
                try:
                    return json.loads(line[5:].strip())
                except Exception:
                    pass
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def handshake():
    call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "opus-eval-pusher", "version": "1"}})
    call("notifications/initialized", notify=True)


def load_episodes():
    with open(EPISODES_FILE, encoding="utf-8") as f:
        eps = json.load(f)
    assert isinstance(eps, list) and eps, "fichier episodes vide ou mal forme"
    for e in eps:
        for k in ("name", "episode_body"):
            assert e.get(k), f"episode sans '{k}': {e}"
        e.setdefault("group_id", GROUP)
        e.setdefault("source", "text")
    return eps


def push(eps):
    for e in eps:
        args = {"name": e["name"], "episode_body": e["episode_body"],
                "group_id": e.get("group_id", GROUP), "source": e.get("source", "text"),
                "source_description": e.get("source_description", "")}
        if e.get("reference_time"):
            args["reference_time"] = e["reference_time"]
        res = call("tools/call", {"name": "add_memory", "arguments": args})
        txt = json.dumps((res or {}).get("result", res))[:300]
        print(f"add_memory[{e['name']}] -> {txt}")


def verify(eps):
    names = [e["name"] for e in eps]
    ep = call("tools/call", {"name": "get_episodes", "arguments": {"group_id": GROUP, "last_n": 30}})
    blob = json.dumps(ep)
    print("get_episodes(empire, last_n=30) :")
    found = [n for n in names if n in blob]
    print(f"  episodes d'eval INGERES retrouves : {found or 'AUCUN (file non drainee ? voir #364)'}")
    nd = call("tools/call", {"name": "search_memory_nodes",
                             "arguments": {"query": "eval module ETAGERE DEJA-MIEUX spannercg rattle bionic-gpt",
                                           "group_ids": [GROUP]}})
    print("search_memory_nodes ->", json.dumps((nd or {}).get("result", nd))[:500])
    ok = len(found) == len(names)
    print("ROUNDTRIP" + (" OK (3/3 ingeres)" if ok else " INCOMPLET - NE PAS marquer prouve"))
    return ok


if __name__ == "__main__":
    eps = load_episodes()
    if "--dry-run" in sys.argv:
        print(json.dumps(eps, ensure_ascii=False, indent=2))
        sys.exit(0)
    handshake()
    if "--verify" in sys.argv:
        sys.exit(0 if verify(eps) else 1)
    push(eps)
    print("\n-- re-lancer avec --verify ~1 min apres pour prouver l'ingestion reelle (roundtrip) --")
