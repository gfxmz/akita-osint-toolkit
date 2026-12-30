# Security model

What AKITA protects, against whom, and where its protection ends.

## Summary

AKITA is a single-user local tool. It protects the integrity of evidence and of the log, keeps secrets out of logs and the browser, limits what tools can do to the machine, and sends no telemetry. It does not protect against an attacker who controls your user account, and it does not make you anonymous.

## Discussion

### Assets

| asset | protection |
|---|---|
| evidence files | content addressing by SHA-256, read-only files, `akita evidence verify` |
| LogVault | hash chain, append-only triggers, RFC 3161 timestamps of the head |
| secrets (API keys, sessions) | Windows Credential Manager; passed only to the tool process environment; never logged or sent to the HUB |
| case data | stays in `AKITA_HOME`; no cloud sync, no telemetry |
| investigator identity | network routes per run; offline tools marked `none` |

### Threats considered

1. **Accidental change of evidence or log.** Hashes and triggers detect or block it.
2. **Later tampering with the record**, including by the investigator. The timestamped chain head makes rewriting earlier entries detectable by a third party ([Chain of custody](chain-of-custody.md)).
3. **A malicious or broken tool.** No shell: parameters are validated and passed as separate arguments. External tools run at pinned versions in their own venv, inside a Job Object that ends the whole process tree on timeout, cancellation or a Runner crash, with memory and process limits.
4. **A malicious web page.** The extension pages have a strict CSP (`script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'`). Markdown and tool output are rendered without `innerHTML`. Remote images in documentation are never loaded. Page access (`<all_urls>`) is an optional permission requested at runtime only for PageLab and cookies.
5. **Another extension or program talking to the engine.** The native messaging manifest allows only the extension id `hub@akita-cat`. The host opens no port.
6. **Leaking lookups to the target.** Routes `proxy` and `tor`; DNS over HTTPS in IPScope; tools that cannot be proxied (`dns`, Telegram tools, `traceroute`) allow only `direct`, so you cannot believe they are proxied when they are not.

### Extension permissions

| permission | used for |
|---|---|
| `nativeMessaging` | talking to the engine |
| `contextMenus`, `activeTab`, `scripting` | context menu actions on the current page (screenshot, HTML, PageLab, selection) |
| `tabs` | tab list, opening the HUB |
| `cookies`, `contextualIdentities` | cookie inspection and containers (Personas) |
| `storage`, `alarms`, `notifications` | watches |
| optional `<all_urls>` | PageLab and cookies, requested when used |

The manifest declares `data_collection_permissions: none`.

### Not protected

- **Your user account.** Anyone who runs code as you can read `AKITA_HOME`, the Credential Manager entries and the browser profile. Use full-disk encryption and a separate account for sensitive work.
- **Anonymity.** Routes change the network path of tool runs only. Browsing in LibreWolf, account logins, writing style and timing can still identify you. The `none` route is not a firewall.
- **Tool honesty.** A pinned version is the version reviewed when it was pinned; it can still contain bugs or collect data. Read the tool pages and licences.
- **Non-Windows systems.** The Job Object sandbox and the Credential Manager are Windows-only; elsewhere secrets are a 0600 file and there are no process limits yet.

### Reporting a vulnerability

See [Contributing](../project/contributing.md#security-issues).

## Primary sources

- Content Security Policy for extensions: <https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/manifest.json/content_security_policy>
- Windows Credential Manager API (CredWrite): <https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credwritew>
