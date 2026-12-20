#!/usr/bin/env python3
"""Ajoute le hook PreToolUse (matcher Bash) de la route dorée à un settings.json de Claude Code, s'il manque.

Usage : poser_hook.py <settings.json> <commande>. Suit les liens (~/.claude-rc/settings.json -> ~/.claude/), garde
tout le reste, écrit de façon atomique. Affiche CHANGE quand le fichier a été écrit, DEJA sinon.
"""
import json
import os
import sys
import tempfile


def poser(reglages, commande):
    """Rend (nouveaux réglages, changé ?)."""
    reglages = dict(reglages)
    hooks = dict(reglages.get("hooks") or {})
    avant = list(hooks.get("PreToolUse") or [])
    for bloc in avant:
        for h in bloc.get("hooks") or []:
            if h.get("type") == "command" and h.get("command") == commande and bloc.get("matcher") == "Bash":
                return reglages, False
    avant.append({"matcher": "Bash", "hooks": [{"type": "command", "command": commande}]})
    hooks["PreToolUse"] = avant
    reglages["hooks"] = hooks
    return reglages, True


def main(chemin, commande):
    chemin = os.path.realpath(chemin)
    try:
        with open(chemin, encoding="utf-8") as f:
            reglages = json.load(f)
    except FileNotFoundError:
        reglages = {}
    nouveaux, change = poser(reglages, commande)
    if not change:
        print("DEJA")
        return 0
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(chemin), prefix=".settings.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(nouveaux, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, chemin)
    print("CHANGE")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
