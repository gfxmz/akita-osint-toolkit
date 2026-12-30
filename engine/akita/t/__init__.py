"""Narzędzia wbudowane AKITA (biblioteka standardowa). Uruchamiane przez Runner:

    python -m akita.t <narzędzie> klucz=wartość ...

Każde narzędzie zwraca słownik; Runner zapisuje go jako `wynik.json`. Konwencja:
  - `findings` / `wyniki`: lista rekordów pokazywana w HUB jako tabela,
  - `relations`: lista {od, relacja, do, źródło} do grafu sprawy,
  - pozostałe proste pola: karty podsumowania.
"""
from __future__ import annotations

import json
import sys
from importlib import import_module

REGISTRY = {
    # ludzie
    "multisearch": "people", "permutator": "people", "translit": "people", "phonescope": "people",
    "mailscope": "people", "stamp": "people", "bazar": "people",
    # www
    "linkscope": "web", "timelab": "web", "safecheck": "web", "patternlab": "web", "myip": "web", "traceroute": "web",
    # firmy
    "registrypl": "corp", "corpscope": "corp", "chainlab": "corp",
    # geo
    "geoconvert": "geo", "geoquery": "geo", "gnomon": "geo", "eter": "geo", "radar": "geo", "spectrum": "geo",
    "guardian": "geo", "raylab": "geo", "ais": "geo",
    # media
    "filelab": "media", "lenslab": "media", "factlab": "media",
    # raport
    "report": "report",
}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not argv or argv[0] not in REGISTRY:
        print(f"Użycie: python -m akita.t <{'|'.join(REGISTRY)}> klucz=wartość ...", file=sys.stderr)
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
