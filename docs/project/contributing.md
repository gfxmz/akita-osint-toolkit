# Contributing

How to change AKITA without breaking the evidence model, the parity between HUB and CLI, or the documentation.

## Content

### Set up

```
git clone <repository URL> akt-osint
cd akt-osint
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### Layout

| path | content |
|---|---|
| `engine/akita/` | Python engine, CLI, TUI, built-in tools |
| `engine/tests/` | engine tests (`python -m pytest` or `python -m unittest discover -s tests`) |
| `extension/hub/` | HUB extension: `src/*.ts`, `static/`, `test/*.cjs` |
| `tools/` | build scripts, catalogue generators, LibreWolf tests |
| `docs/` | documentation (single source) |
| `plans/` | plans and decisions in progress |

### Rules

1. **Engine core: standard library only** (ADR-007). Dependencies belong in Runner tools, each in its own venv.
2. **No shell.** New tools go into `tools.json` with a `pattern` or `choices` for every `value` parameter and the narrowest `routes`.
3. **Everything that produces material goes through the evidence store and LogVault.** Never write case files outside `AKITA_HOME`, never update or delete log entries.
4. **HUB–CLI parity.** A new RPC method needs a CLI command and an entry in `PARITY` (`cli_process.py`); `ParityTest` enforces it.
5. **TypeScript strict**, no `innerHTML`, no inline scripts (CSP).
6. **Documentation with the change.** A new tool, command or RPC method fails `test_docs.py` until `python tools/build_docs.py` has generated its page; fill the manual blocks of a new tool page. Add a `### Documentation` line to `CHANGELOG.md`.

### Checks before a pull request

```
cd engine; python -m pytest -q; cd ..
cd extension\hub; npm test; cd ..\..
python tools\build_docs.py
python tools\build_xpi.py
python tools\test_process_librewolf.py    # needs LibreWolf; refreshes dist/ui screenshots
```

### Commit messages

Imperative mood, one subject line under 72 characters, a body explaining why when it is not obvious.

### Security issues

Do not open a public issue for a vulnerability that exposes evidence, secrets or the investigator. Report it privately to the maintainer (GitHub: private vulnerability reporting on the repository) with steps to reproduce and the affected version. See [Security model](../explanation/security-model.md) for what AKITA does and does not protect.

### Licence of contributions

Code contributions are accepted under GPL-3.0-only, documentation under CC BY-SA 4.0 ([Licences](licenses.md)).
