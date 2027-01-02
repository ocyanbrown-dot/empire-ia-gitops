#!/usr/bin/env python3
"""Regenere nomad/brouillons/openbao-roles.json depuis la SOURCE UNIQUE : le bloc `initialize` de
nomad/jobs/openbao.nomad.hcl (directive DRY — le meme contenu n'est ecrit qu'une fois).

Le bloc `initialize` d'OpenBao ne rejoue qu'au bootstrap d'un stockage vide ; sur le vault VIVANT, le brouillon
nomad/brouillons/openbao-administration.nomad.hcl rejoue, idempotemment et en un lancement, les requetes EN PORTEE :
toutes les policies ACL (sys/policies/acl/*) et tous les roles jwt-nomad (auth/jwt-nomad/role/*). Sont EXCLUES a
dessein : les montages de moteurs (sys/mounts/*, sys/auth/* — non idempotents, re-ecrire = 400 « path already in use »),
la config jwt-nomad (ni policy ni role) et le secret canari (donnee, hors « ACL seulement »).

Ce module est AUSSI la bibliotheque du garde-fou tests/test_openbao_admin_roles.py : le meme parseur extrait les
requetes du bloc initialize, et le test refuse toute derive entre le JSON committe et la source.

  python3 ci/regenere_openbao_roles.py   # reecrit nomad/brouillons/openbao-roles.json

Parseur : sous-ensemble HCL (zero dependance ; python-hcl2 n'est pas installe). Il couvre exactement ce que le bloc
initialize utilise : objets { }, listes [ ], chaines "..." (avec \\" et \\\\), booleens, entiers, blocs `type "label" { }`.
Le bloc initialize ne contient pas de templating consul-template ([[ ]]), donc il se parse tel quel.
"""
import json
import os
import re
import sys

EN_PORTEE = (r"sys/policies/acl/", r"auth/jwt-nomad/role/")

COMMENTAIRE = (
    "Genere par ci/regenere_openbao_roles.py depuis la SOURCE UNIQUE (bloc initialize de "
    "nomad/jobs/openbao.nomad.hcl). NE PAS editer a la main. Projection sh-lisible des requetes idempotentes "
    "(policies ACL + roles jwt-nomad) que nomad/brouillons/openbao-administration.nomad.hcl rejoue sur le vault "
    "VIVANT. Garde-fou anti-derive : tests/test_openbao_admin_roles.py."
)


def _tokenize(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "#" or (c == "/" and i + 1 < n and s[i + 1] == "/"):
            while i < n and s[i] != "\n":
                i += 1
            continue
        if c == '"':
            j, buf = i + 1, []
            while j < n:
                if s[j] == "\\" and j + 1 < n:
                    buf.append(s[j + 1])
                    j += 2
                    continue
                if s[j] == '"':
                    break
                buf.append(s[j])
                j += 1
            toks.append(("str", "".join(buf)))
            i = j + 1
            continue
        if c in "{}[]=,":
            toks.append((c, c))
            i += 1
            continue
        j = i
        while j < n and (s[j].isalnum() or s[j] in "_./-"):
            j += 1
        if j == i:
            i += 1
            continue
        toks.append(("word", s[i:j]))
        i = j
    return toks


class _P:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def next(self):
        tok = self.t[self.i]
        self.i += 1
        return tok


def _value(p):
    typ, val = p.peek()
    if typ == "{":
        p.next()
        return _object(p)
    if typ == "[":
        p.next()
        return _list(p)
    p.next()
    if typ == "str":
        return val
    if typ == "word":
        if val == "true":
            return True
        if val == "false":
            return False
        if re.fullmatch(r"-?\d+", val):
            return int(val)
        return val
    raise ValueError("valeur inattendue: %r" % ((typ, val),))


def _object(p):
    """Corps d'objet (apres '{') : entrees `cle = valeur` et blocs `type "label" { ... }`."""
    d = {}
    while True:
        typ, _ = p.peek()
        if typ == "}":
            p.next()
            return d
        if typ == ",":
            p.next()
            continue
        _, key = p.next()
        ntyp, _ = p.peek()
        if ntyp == "=":
            p.next()
            d[key] = _value(p)
        else:
            while p.peek()[0] == "str":
                p.next()
            assert p.peek()[0] == "{", "bloc %r sans corps" % key
            p.next()
            d.setdefault("_blocs", []).append((key, _object(p)))


def _list(p):
    out = []
    while True:
        typ, _ = p.peek()
        if typ == "]":
            p.next()
            return out
        if typ == ",":
            p.next()
            continue
        out.append(_value(p))


def config_openbao(texte_job):
    """Le gabarit local/openbao.hcl, comme tests/test_openbao.py."""
    m = re.search(r'destination = "local/openbao.hcl".*?<<-EOT\n(.*?)\n\s*EOT', texte_job, re.S)
    assert m, "gabarit local/openbao.hcl absent"
    return m.group(1)


def requetes_initialize(texte_job):
    """{path: data} de TOUTES les requetes des blocs initialize (aucun [[ ]] dans ce bloc)."""
    conf = config_openbao(texte_job)
    i = conf.find('initialize "')
    assert i >= 0, "aucun bloc initialize"
    racine = _value(_P(_tokenize("{\n" + conf[i:] + "\n}")))
    out = {}
    for typ, corps in racine.get("_blocs", []):
        if typ != "initialize":
            continue
        for t2, c2 in corps.get("_blocs", []):
            if t2 == "request":
                out[c2["path"]] = {k: v for k, v in c2.get("data", {}).items() if k != "_blocs"}
    return out


def requetes_en_portee(texte_job):
    """Sous-ensemble a rejouer sur le vault vivant : policies ACL + roles jwt-nomad (idempotents)."""
    return {p: d for p, d in requetes_initialize(texte_job).items()
            if any(re.match(pref, p) for pref in EN_PORTEE)}


def charge(texte_job):
    return {"_commentaire": COMMENTAIRE,
            "requetes": [{"path": p, "body": b} for p, b in requetes_en_portee(texte_job).items()]}


def main():
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    job = open(os.path.join(racine, "nomad/jobs/openbao.nomad.hcl"), encoding="utf-8").read()
    cible = os.path.join(racine, "nomad/brouillons/openbao-roles.json")
    data = charge(job)
    with open(cible, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print("ecrit %s (%d requetes)" % (cible, len(data["requetes"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
