# Research Telegram channels

Collect the history of public channels and map the network between them.

## When to use it

A case involves public Telegram channels: their posts, forwards and mentions.

## Prerequisites

- Your own Telegram account and API credentials from <https://my.telegram.org> (API ID and API hash).
- The tools installed (one repository serves all three):

  ```
  akita tool install telegram-fetch
  ```

## Steps

1. **Secrets.** Store the credentials in the Windows Credential Manager (prompt without echo):

   ```
   akita secret set telegram API_ID
   akita secret set telegram API_HASH
   ```

2. **Log in once.** Telegram sends a code; the session is stored as the secret `TG_SESSION_STRING`:

   ```
   akita tool login telegram-fetch
   ```

3. **Fetch the history** of listed channels ([telegram-fetch](../reference/tools/telegram-fetch.md)):

   ```
   akita tool start telegram-fetch -p channels="@channel1,@channel2" -p since=2026-01-01
   akita tool status <job>
   ```

4. **Crawl the network** from seed channels ([telegram-crawl](../reference/tools/telegram-crawl.md)):

   ```
   akita tool start telegram-crawl -p seeds="@channel1" -p depth=2 -p per_level=20
   ```

5. **Analyse offline** ([telegram-network](../reference/tools/telegram-network.md)): rankings, communities, an HTML graph and a Gephi export, attached as evidence:

   ```
   akita tool run telegram-network -p run=<telegram-crawl job id>
   ```

## Expected result

Raw channel data (34 columns) and a channel network, each in a run folder with SHA-256 hashes and a LogVault entry.

## When something fails

- "missing secret API_ID": step 1 was skipped or used another group name.
- Flood-wait errors: Telegram limits the request rate; lower `limit` or `per_level` and run as a background job.
- Proxy or Tor ignored: Telethon does not use proxy variables, so these tools allow only the `direct` route.

> **Warning:** the session string gives full access to your Telegram account. It lives only in the Credential Manager; never paste it into notes or the console.
