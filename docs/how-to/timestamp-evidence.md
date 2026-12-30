# Timestamp evidence (RFC 3161)

Prove that evidence and the log existed no later than a given time.

## When to use it

At the end of each working session, after building a report, and before sharing results. Background: [Chain of custody](../explanation/chain-of-custody.md).

## Prerequisites

Network access to a Time-Stamping Authority. Only a hash is sent.

## Steps

1. **Timestamp the chain head**, which covers every earlier log entry:

   ```
   akita stamp log
   ```

   HUB: **LogVault** → **RFC 3161 timestamp**.

2. **Timestamp a single file** when it matters on its own (path or evidence hash):

   ```
   akita stamp file C:\case\capture.png
   akita stamp file 3f2a9c1b
   ```

3. **Choose the TSA** with `--tsa freetsa` (default), `--tsa digicert` or `--tsa sectigo`.

4. **Verify** the stored timestamps (HUB: **Verify timestamps**):

   ```
   akita stamp list
   akita stamp verify
   ```

5. **Automate:** `"tsa_auto": true` in [settings](../reference/settings.md) timestamps every run manifest.

## Expected result

A `.tsr` token stored as evidence and a `stamp` entry in LogVault for each timestamp. `akita stamp verify` always checks status, target hash, nonce and time; with OpenSSL (shipped with Git for Windows) it also verifies the TSA signature and certificate chain.

## When something fails

- No network: the stamp fails; with `tsa_auto` the run still finishes and the error is added to the job.
- "signature not verified": OpenSSL or the TSA's CA certificates are missing. Certificates for DigiCert and Sectigo are not configured yet, so their tokens are checked without the signature.
