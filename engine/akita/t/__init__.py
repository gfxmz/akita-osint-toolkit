"""AKITA built-in tools (standard library). Run by the Runner:

    python -m akita.t <tool> key=value ...

Every tool returns a dict; the Runner stores it as `result.json`. Convention:
  - `results` (or `findings`): list of records shown in the HUB as a table,
  - `relations`: list of {from, relation, to, source} for the case graph,
  - other simple fields: summary cards.
"""
from __future__ import annotations

import json
import sys
from importlib import import_module

REGISTRY = {
    # people
    "multisearch": "people", "permutator": "people", "translit": "people", "phonescope": "people",
    "mailscope": "people", "stamp": "people", "bazar": "people",
    # www
    "linkscope": "web", "timelab": "web", "safecheck": "web", "patternlab": "web", "myip": "web", "traceroute": "web",
    # companies
    "registrypl": "corp", "corpscope": "corp", "chainlab": "corp",
    # geo
    "geoconvert": "geo", "geoquery": "geo", "gnomon": "geo", "eter": "geo", "radar": "geo", "spectrum": "geo",
    "guardian": "geo", "raylab": "geo", "ais": "geo",
    # media
    "filelab": "media", "lenslab": "media", "factlab": "media",
    # report
    "report": "report",
}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not argv or argv[0] not in REGISTRY:
        print(f"Usage: python -m akita.t <{'|'.join(REGISTRY)}> key=value ...", file=sys.stderr)
        return 2
    from ..net import install_socks_from_env
    install_socks_from_env()
    name = argv[0]
    kw = {}
    for a in argv[1:]:
        k, sep, v = a.partition("=")
        if sep and v != "":
            kw[k] = v
    mod = import_module(f".{REGISTRY[name]}", __package__)
    try:
        res = getattr(mod, name)(**kw)
    except (ValueError, KeyError) as e:
        print(f"{name}: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    return 0
