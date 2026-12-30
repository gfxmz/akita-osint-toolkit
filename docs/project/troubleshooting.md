# Troubleshooting

## Content

### "engine unavailable" in the HUB

The extension cannot start the native host.

1. Check the registration: `akita host status`. `manifest_exists` must be `true` and both registry keys must point to `%LOCALAPPDATA%\AKITA\host\com.akita.engine.json`.
2. Register again: `akita host install`, then reload the extension (`about:debugging` → **Reload**).
3. Check that `python` in the launcher `%LOCALAPPDATA%\AKITA\host\akita-host.bat` still exists (a Python upgrade can move it); `akita host install` rewrites it.
4. The extension id must be `hub@akita-cat`; a self-built extension with another id is refused by the host manifest.

### "Response too large; narrow the query"

Messages from the host to the browser are limited to 1 MiB. Use a smaller `limit`, open the result with `akita tool result`, or read the files in the run folder.

### A tool shows "NO" in `akita tool list`

It is not installed: `akita tool install <tool>`, or **Install** in the Tools tab. Tools from Git need Git on `PATH`.

### "missing secret …" before a run

Store the secret: `akita secret set <group> <NAME>`. The group is shown by `akita tool info <tool>`.

### "No proxy" or Tor not reachable

Set `routes.proxy` in `settings.json`, or start the Tor service (9050) or Tor Browser (9150). See [Use Tor or a proxy](../how-to/use-tor-or-proxy.md).

### A job stays "running"

`akita tool status <job>` shows the latest output. Cancel with `akita tool cancel <job>`; the Job Object ends the whole process tree. A job whose process has disappeared is marked as failed.

### `akita log verify` or `akita evidence verify` reports problems

Stop working on the case. Do not "fix" the database. Compare with a backup, record what happened in a journal note, and see [Chain of custody](../explanation/chain-of-custody.md).

### Timestamp: "signature not verified"

OpenSSL is not on `PATH` (it ships with Git for Windows) or the TSA's CA certificates are missing in `%LOCALAPPDATA%\AKITA\tsa\<name>\`. DigiCert and Sectigo certificates are not configured yet.

### Documentation tab is empty

The extension was built without documentation. Run `python tools/build_docs.py` (or `npm run build` in `extension/hub`), rebuild the XPI and reload.

### `akita docs` says "Documentation not found"

Set `AKITA_DOCS` to the `docs` folder of the repository, or reinstall the engine so the packaged copy is present.
