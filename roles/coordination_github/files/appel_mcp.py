#!/usr/bin/env python3
"""Appel réel au github-mcp-server (colle, aucun modèle) : initialize puis list_issues en stdio.

Coordinateur 17/12 19:34Z : la preuve doit montrer que le serveur MCP répond, pas seulement l'API.
Le jeton vient de l'environnement (GITHUB_PERSONAL_ACCESS_TOKEN), jamais d'un argument ni d'un fichier écrit.
Sortie, une ligne : « MCP_OK <n issues> » ou « MCP_ERREUR <raison> ». --tester n'appelle rien.
"""
import json
import os
import subprocess
import sys


def compte(texte):
    try:
        d = json.loads(texte)
    except ValueError:
        return None
    if isinstance(d, list):
        return len(d)
    if isinstance(d, dict):
        for cle in ("issues", "items", "nodes"):
            if isinstance(d.get(cle), list):
                return len(d[cle])
    return None


def appel(binaire, depot):
    proprio, nom = depot.split("/", 1)
    p = subprocess.Popen([binaire, "stdio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "empire-preuve", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "list_issues", "arguments": {"owner": proprio, "repo": nom, "state": "OPEN"}}},
    ]
    try:
        for m in msgs:
            p.stdin.write(json.dumps(m) + "\n")
            p.stdin.flush()
        for ligne in p.stdout:
            try:
                r = json.loads(ligne)
            except ValueError:
                continue
            if r.get("id") != 2:
                continue
            if "error" in r:
                return "MCP_ERREUR " + str(r["error"].get("message", "erreur"))[:120]
            res = r.get("result", {})
            if res.get("isError"):
                return "MCP_ERREUR " + " ".join(c.get("text", "") for c in res.get("content", []))[:120]
            for c in res.get("content", []):
                n = compte(c.get("text", ""))
                if n is not None:
                    return "MCP_OK %d" % n
            return "MCP_OK réponse sans liste lisible"
        return "MCP_ERREUR aucune réponse"
    finally:
        p.kill()


def main():
    if "--tester" in sys.argv:
        assert compte('{"issues":[1,2]}') == 2 and compte("[1]") == 1 and compte("x") is None
        print("APPEL_MCP_OK")
        return 0
    if not os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN"):
        print("MCP_ERREUR jeton absent")
        return 0
    print(appel(sys.argv[1], sys.argv[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
