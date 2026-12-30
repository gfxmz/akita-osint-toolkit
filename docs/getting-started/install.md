# Install on Windows

Install the AKITA engine, register it with LibreWolf and load the HUB extension. Everything installs for the current user; no administrator rights are needed.

## What you will learn

How to get a working engine, CLI and HUB on Windows 10 or 11, and how to check that the parts talk to each other.

## Before you start

| requirement | version | install |
|---|---|---|
| Python | 3.11 or newer, on `PATH` | [python.org](https://www.python.org/downloads/) (tick "Add python.exe to PATH") |
| Node.js | 20 or newer (builds the extension) | `winget install OpenJS.NodeJS.LTS` |
| LibreWolf | current | `winget install LibreWolf.LibreWolf` ([librewolf.net](https://librewolf.net/installation/windows/)) |
| Git | any | `winget install Git.Git` (only to clone the repository and for Runner tools from Git) |

AKITA supports only LibreWolf (see [ADR-002](../explanation/design-decisions.md)).

## Steps

1. Get the source:

   ```
   git clone <repository URL> akt-osint
   cd akt-osint
   ```

2. Run the installer in PowerShell:

   ```
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

   It performs five steps:

   | step | what happens |
   |---|---|
   | 1/5 | `pip install -e engine[tui]`: the engine, the `akita` command and the optional TUI (Textual). |
   | 2/5 | Engine tests (`python -m unittest`). Skip with `-SkipTests`. |
   | 3/5 | `akita host install`: writes the native messaging manifest to `%LOCALAPPDATA%\AKITA\host\` and registers it under `HKCU\Software\LibreWolf\NativeMessagingHosts` and `HKCU\Software\Mozilla\NativeMessagingHosts`. |
   | 4/5 | Builds the documentation and the extension (`tools/build_xpi.py`) into `dist\akita-hub-<version>.xpi`. |
   | 5/5 | Looks for LibreWolf and opens `about:debugging`. |

3. Load the extension in LibreWolf, one of two ways:

   - **Temporary (testing):** `about:debugging#/runtime/this-firefox` → "Load Temporary Add-on" → `extension\hub\build\manifest.json`. It disappears when the browser closes.
   - **Permanent (unsigned):** `about:config` → set `xpinstall.signatures.required` to `false`; then `about:addons` → gear icon → "Install Add-on From File" → the `.xpi` from `dist\`.

4. Open the HUB: click the AKITA icon in the toolbar, or right-click a page → "AKITA: open HUB".

## What you have now

Check the three parts:

```test
akita --version
akita host status
akita tool list
```

- `akita host status` shows `manifest_exists: true` and the registry paths.
- In the HUB the engine status in the top bar shows the version; the Board opens without an error.
- `akita tool list` shows 59 tools; built-in tools are available at once, the others show `NO` until installed.

Install an external tool when you first need it:

```
akita tool install maigret
```

## Uninstall

```
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Uninstall
```

This removes the host registration and the engine package. Case data in `%LOCALAPPDATA%\AKITA` is left untouched; delete it by hand if you want to.

## Next steps

- [Your first case](first-case.md)
- [Interface tour](interface-tour.md)
- If the HUB says the engine is not connected: [Troubleshooting](../project/troubleshooting.md).
