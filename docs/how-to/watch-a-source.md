# Watch a source

Re-run a tool periodically and get notified about new results.

## When to use it

A search, a channel or a domain should be monitored for changes: new posts, new subdomains, new lookalike domains.

## Prerequisites

- LibreWolf is running with the HUB extension (watches run in the extension's background page).
- The tool is installed and takes no `file` or `run` parameter.

## Steps

1. Open **Tools**, choose the tool, fill the form and the route.
2. Click **Watch**, give a title and an interval in minutes (minimum 15).
3. The first run records the current result rows as seen. Every later run compares its result table with them.
4. New rows are written to today's journal of the case as a table (up to 25 rows) and shown as a desktop notification.
5. Manage watches in the Tools tab: run now or remove.

## Expected result

Each run is a normal background tool run: run folder, evidence, `tool.run` in LogVault. The journal entries are notes, so their hashes are logged too.

## When something fails

- No notifications: allow notifications for LibreWolf in the Windows settings.
- Watches pause while LibreWolf is closed and resume on the next start.
- A failing run is stored as the watch's last error and retried at the next interval.

> **Note:** watches are stored in the browser profile (`storage.local`), not in `AKITA_HOME`, and have no CLI counterpart yet. On the command line, schedule `akita tool start` with the Windows Task Scheduler instead.
