# FAQ

## Content

### Does AKITA send my data anywhere?

No telemetry. Data leaves the computer only when you run a tool that queries a service (shown by its routes on the tool page), when you request an RFC 3161 timestamp (a hash only), or when you install a tool.

### Why only LibreWolf?

Containers, stable extension ids and a background page with DOM, without maintaining two builds ([ADR-002](../explanation/design-decisions.md)).

### Can I use AKITA without the browser?

Yes. The CLI has every function of the HUB except browser features (tabs, cookies, containers, page context menu, watches). See [CLI quickstart](../getting-started/cli-quickstart.md).

### Does Tor make me anonymous?

No. The `tor` route changes the network path of tool runs. Your browser, accounts, timing and writing can still identify you. See [Security model](../explanation/security-model.md).

### Can I delete a LogVault entry?

No, by design. Entries are append-only and chained. If something was logged by mistake, add a journal note explaining it. To remove a whole case's data you can delete `AKITA_HOME`, but then the chain of every case is gone.

### Is a hash proof that a photo is real?

No. A hash proves the file has not changed since it was hashed. Authenticity is a matter of [verification](../process/verification.md).

### A username matches on 40 sites. Is it the same person?

Not necessarily. Treat matches as leads and confirm each by content ([Profile an account](../how-to/profile-an-account.md)).

### Where are my files?

In `%LOCALAPPDATA%\AKITA` on Windows ([Data folders](../reference/data-folders.md)). `akita docs path` shows where the documentation is.

### How do I open documentation for what I am looking at?

The **?** button next to a stage title or a tool name, **Ctrl+K** (results under "Docs"), `akita docs <topic>` in the terminal, **F1** in `akita tui`.

### Is there a Polish version?

The interface and documentation are in English from 0.1-alpha.1. A Polish translation of the documentation is planned ([Roadmap](roadmap.md)).
