#!/usr/bin/env python3
"""Appels réels au github-mcp-server officiel (colle, aucun modèle), en stdio.

Coordinateur 17/12 19:34Z : la preuve montre que le serveur MCP répond (list_issues), pas seulement l'API.
Coordinateur 17/12 20:12Z : le tableau Projects « Empire IA » est créé par projects_write s'il n'existe pas, puis chaque
issue ouverte y est ajoutée (add_project_item est idempotent côté GitHub : un élément déjà là est rendu tel quel).
Le jeton vient de l'environnement (GITHUB_PERSONAL_ACCESS_TOKEN), jamais d'un argument ni d'un fichier écrit.
Sortie : une ligne « MCP_OK <n issues> » ou « MCP_ERREUR <raison> », puis une ligne « PROJET_OK … » ou « PROJET_ERREUR … ».
--tester n'appelle rien.
"""
import json
import os
import subprocess
import sys

PROJET = "Empire IA"


def compte(texte):
    d = lire(texte)
    if isinstance(d, list):
        return len(d)
    if isinstance(d, dict):
        for cle in ("issues", "items", "nodes"):
            if isinstance(d.get(cle), list):
                return len(d[cle])
    return None


def lire(texte):
    try:
        return json.loads(texte)
    except ValueError:
        return None


def objets(d):
    """Tous les objets JSON imbriqués (la forme exacte des réponses du serveur peut changer d'une version à l'autre)."""
    if isinstance(d, dict):
        yield d
        for v in d.values():
            yield from objets(v)
    elif isinstance(d, list):
        for v in d:
            yield from objets(v)


class Serveur:
    def __init__(self, binaire):
        self.p = subprocess.Popen([binaire, "stdio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True)
        self.n = 1
        self.envoi({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "empire-preuve", "version": "1"}}})
        self.attendre(1)
        self.envoi({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def envoi(self, m):
        self.p.stdin.write(json.dumps(m) + "\n")
        self.p.stdin.flush()

    def attendre(self, ident):
        for ligne in self.p.stdout:
            r = lire(ligne)
            if isinstance(r, dict) and r.get("id") == ident:
                return r
        raise RuntimeError("aucune réponse")

    def outil(self, nom, arguments):
        """Rend (texte, None) ou (None, erreur)."""
        self.n += 1
        self.envoi({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                    "params": {"name": nom, "arguments": arguments}})
        r = self.attendre(self.n)
        if "error" in r:
            return None, str(r["error"].get("message", "erreur"))[:160]
        res = r.get("result", {})
        texte = " ".join(c.get("text", "") for c in res.get("content", []))
        return (None, texte[:160]) if res.get("isError") else (texte, None)

    def fin(self):
        self.p.kill()


def issues(s, proprio, nom):
    texte, err = s.outil("list_issues", {"owner": proprio, "repo": nom, "state": "OPEN"})
    if err:
        return "MCP_ERREUR " + err, []
    n = compte(texte)
    nums = sorted({o["number"] for o in objets(lire(texte)) if isinstance(o.get("number"), int) and "title" in o})
    return ("MCP_OK %d" % n) if n is not None else "MCP_OK réponse sans liste lisible", nums


def projet(s, proprio, nom, nums):
    texte, err = s.outil("projects_list", {"method": "list_projects", "owner": proprio, "owner_type": "user",
                                           "query": PROJET + " is:open"})
    if err:
        return "PROJET_ERREUR lecture : " + err
    trouves = [o for o in objets(lire(texte)) if o.get("title") == PROJET and isinstance(o.get("number"), int)]
    cree = False
    if not trouves:
        texte, err = s.outil("projects_write", {"method": "create_project", "owner": proprio, "owner_type": "user",
                                                "title": PROJET})
        if err:
            return "PROJET_ERREUR création : " + err
        trouves = [o for o in objets(lire(texte)) if isinstance(o.get("number"), int)]
        if not trouves:
            return "PROJET_ERREUR création sans numéro lisible"
        cree = True
    numero = trouves[0]["number"]
    ajoutes, echecs = 0, []
    for i in nums:
        _, err = s.outil("projects_write", {"method": "add_project_item", "owner": proprio, "owner_type": "user",
                                            "project_number": numero, "item_type": "issue", "item_owner": proprio,
                                            "item_repo": nom, "issue_number": i})
        if err:
            echecs.append("#%d" % i)
        else:
            ajoutes += 1
    ligne = "PROJET_OK « %s » n°%d %s, %d issues dans le tableau" % (PROJET, numero, "créé" if cree else "déjà là",
                                                                     ajoutes)
    return ligne + (", échec pour " + " ".join(echecs) if echecs else "")


def main():
    if "--tester" in sys.argv:
        assert compte('{"issues":[1,2]}') == 2 and compte("[1]") == 1 and compte("x") is None
        d = {"projects": [{"title": "Empire IA", "number": 3}], "pageInfo": {}}
        assert [o["number"] for o in objets(d) if o.get("title") == "Empire IA"] == [3]
        print("APPEL_MCP_OK")
        return 0
    if not os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN"):
        print("MCP_ERREUR jeton absent")
        return 0
    proprio, nom = sys.argv[2].split("/", 1)
    s = Serveur(sys.argv[1])
    try:
        ligne, nums = issues(s, proprio, nom)
        print(ligne)
        print(projet(s, proprio, nom, nums) if ligne.startswith("MCP_OK") else "PROJET_ERREUR issues illisibles")
    except (RuntimeError, OSError) as e:
        print("MCP_ERREUR " + str(e)[:120])
    finally:
        s.fin()
    return 0


if __name__ == "__main__":
    sys.exit(main())
