# Migrate data from development builds

Move cases from the Polish-language development builds (9.0.0-alpha.1 to 9.0.0-beta.6) to 0.1-alpha.1.

## When to use it

You used a development build and have data in `%LOCALAPPDATA%\AKITA`.

## Prerequisites

Close LibreWolf and every running `akita` process. Copy the data folder first.

## Steps

1. Back up:

   ```
   Copy-Item -Recurse $env:LOCALAPPDATA\AKITA $env:USERPROFILE\AKITA-backup
   ```

2. Install 0.1-alpha.1 ([Install on Windows](../getting-started/install.md)).

3. Run any command; the engine migrates once on start:

   ```
   akita case list
   ```

   - folders and files are renamed (`przebiegi` → `runs`, `tablica` → `board`, `notatki` → `notes`, `dowody` → `evidence`, `narzedzia` → `tools`, `zadania` → `jobs`, `ustawienia.json` → `settings.json` and others; full list in [Data folders](../reference/data-folders.md));
   - boards are upgraded when loaded: stage ids, columns, verdicts, pin kinds and plan keys.

4. Check integrity:

   ```
   akita log verify
   akita evidence verify
   ```

## Expected result

All cases are visible with their boards, evidence and notes. LogVault entries are not rewritten: old entries keep their Polish values (for example `etap` instead of `stage`), which keeps the hash chain valid. The engine and the report read both.

## When something fails

- A folder was not renamed: the target already existed. Merge by hand from the backup.
- `log verify` fails: compare with the backup. The migration renames folders and upgrades board files; it does not change the database.
