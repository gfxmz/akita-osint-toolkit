# Use Tor or a proxy

Choose the network path of each tool run, so that lookups do not reveal you when they should not.

## When to use it

Before any lookup the target can see (its own servers, login forms, tracking links), or when results depend on the country you appear to come from.

## Prerequisites

- Tor: the Tor service on port 9050, or Tor Browser running (port 9150).
- Proxy: an HTTP or SOCKS proxy address.

## Steps

1. Set the addresses in `AKITA_HOME\settings.json` if they differ from the defaults ([Settings](../reference/settings.md)):

   ```json
   { "routes": { "tor": "socks5h://127.0.0.1:9150", "proxy": "http://127.0.0.1:8080" } }
   ```

2. Check where you exit with [MyIP](../reference/tools/myip.md):

   ```
   akita tool run myip --route tor
   ```

3. Run tools with a route: the **route** field in the HUB tool form, the `--route` option in the CLI:

   ```
   akita tool start ipscope example.com --route tor
   akita task run t-1a2b3c --route proxy
   ```

## Expected result

The route is recorded in the run manifest and in LogVault. Before starting, AKITA checks that the proxy or Tor answers and refuses to run otherwise.

| route | behaviour |
|---|---|
| `direct` | no intermediary |
| `proxy` | `routes.proxy`, passed as `HTTP(S)_PROXY` and `ALL_PROXY` |
| `tor` | Tor SOCKS5; host names are resolved by the proxy (`socks5h`) |
| `none` | offline tool; traffic is pointed at a closed port to catch accidental connections |

## When something fails

- "No proxy": set `routes.proxy`.
- Tor not reachable: start the Tor service or Tor Browser.
- A tool offers only `direct`: `dns` (system DNS would bypass the proxy), the Telegram tools and `tg-phone` (Telethon ignores proxy variables), `traceroute` (ICMP does not pass a proxy), `ais`.

> **Warning:** the `none` route is not a firewall (Windows Firewall rules are planned). Browsing in LibreWolf itself does not follow these routes; configure the browser separately.
