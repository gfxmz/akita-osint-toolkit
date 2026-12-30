# Settings, environment and secrets

## settings.json

File: `AKITA_HOME/settings.json`. All keys are optional.

```json
{
  "routes": {
    "tor":   "socks5h://127.0.0.1:9150",
    "proxy": "http://127.0.0.1:8080"
  },
  "tsa_auto": true,
  "tsa": "freetsa"
}
```

| key | default | meaning |
|---|---|---|
| `routes.tor` | `socks5h://127.0.0.1:9050`, falling back to `9150` (Tor Browser) | Tor SOCKS address. |
| `routes.proxy` | none | Proxy for the `proxy` route; without it the route fails. |
| `tsa_auto` | `false` | Timestamp every run manifest automatically (RFC 3161). A network failure does not break the run. |
| `tsa` | `freetsa` | TSA used by `tsa_auto`: `freetsa`, `digicert`, `sectigo`. |

## Environment variables

| variable | set by | meaning |
|---|---|---|
| `AKITA_HOME` | user | Data folder location. |
| `AKITA_NOTES` | user | Notes folder location. |
| `EDITOR` | user | Editor for `akita note edit` (default Notepad on Windows, nano elsewhere). |
| `AKITA_PROXY`, `ALL_PROXY`, `HTTPS_PROXY`, `HTTP_PROXY` | Runner | Set for the tool process according to the route. |
| `AKITA_DNS_BLOCKED` | Runner | Set for offline tools (`none` route). |
| `AKITA_RUN_DIR` | Runner | Run folder of the current job. |
| `PYTHONUTF8`, `PYTHONIOENCODING`, `PYTHONUNBUFFERED` | Runner | Force UTF-8 and unbuffered output in tools. |

The `none` route points the proxy at a dead address (`127.0.0.1:9`) to catch accidental connections. It is not a firewall.

## Secrets

Windows: Credential Manager, target `AKITA/<group>/<NAME>`. Other systems: `secrets.json` with 0600 permissions. Names match `^[A-Za-z0-9_.-]{1,64}$`. Values go only into the environment of the tool process; they never reach LogVault or the HUB.

```
akita secret set telegram API_HASH      # prompts without echo
akita secret list
akita secret delete telegram API_HASH
akita tool login <tool>                 # interactive login that stores a session
```

Which tool needs which secret is listed on its page in [Tools](tools.md).
