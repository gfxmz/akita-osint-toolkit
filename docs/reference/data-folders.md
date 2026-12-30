# Data folders (AKITA_HOME)

All engine data lives in one folder:

| system | default location |
|---|---|
| Windows | `%LOCALAPPDATA%\AKITA` |
| Linux, macOS | `$XDG_DATA_HOME/akita` (default `~/.local/share/akita`) |

The `AKITA_HOME` environment variable overrides the location; `AKITA_NOTES` moves only the notes folder (for example into an existing Obsidian vault).

## Contents

| path | content |
|---|---|
| `akita.db` | SQLite database (WAL mode): tables `cases`, `log` (LogVault), `evidence`. |
| `evidence/<aa>/<sha256>` | Evidence store. File name = SHA-256 of the content, `<aa>` = its first two characters. Files are read-only. |
| `runs/<case>/<job>/` | Run folders: tool output, `result.json`, `_manifest.json`. |
| `jobs/<job>.json` | Background job state (status, exit code, files, manifest hash, LogVault sequence). |
| `board/<case>.json` | Board state, format `akita-board/1`. |
| `notes/<case>/` | Markdown notes with YAML frontmatter; `journal/` holds daily journal entries. |
| `tools/<repo>-<commit12>/`, `tools/pypi-<package>-<version>/` | Installed Runner tools, each with its own venv. |
| `host/` | Native messaging manifest `com.akita.engine.json` and the launcher `akita-host.bat`. |
| `tsa/<name>/` | CA certificates used to verify timestamps of a TSA. |
| `settings.json` | Settings, see [Settings](settings.md). |
| `user_tools.json` | Custom tool definitions, see [Add a custom tool](../how-to/add-a-custom-tool.md). |
| `state.json` | Active case and other engine state. |
| `secrets.json` | Only on non-Windows systems: secrets with 0600 permissions. |

## Legacy names

Development builds before 0.1-alpha.1 used Polish names. On first start the engine renames them once: `przebiegi` → `runs`, `tablica` → `board`, `notatki` → `notes`, `dowody` → `evidence`, `narzedzia` → `tools`, `zadania` → `jobs`, `narzedzia.json` → `user_tools.json`, `ustawienia.json` → `settings.json`, `sekrety.json` → `secrets.json`, `stan.json` → `state.json`, `obserwacje.json` → `watches.json`, and `notes/<case>/dziennik` → `journal`. An existing target is never overwritten. See [Migrate old data](../how-to/migrate-old-data.md).

## Backup

Copy the whole folder while no AKITA process runs. Then check the copy with `akita log verify` and `akita evidence verify`.
