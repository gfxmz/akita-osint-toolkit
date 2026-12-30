# Your first case

Run a small investigation through all eight stages: who operates `example.com`? The domain is reserved for documentation ([RFC 2606](https://www.rfc-editor.org/rfc/rfc2606)), so the exercise touches no real person.

## What you will learn

- how a case, its plan, tasks, triage decisions, evidence and verification cards fit together;
- what AKITA records in LogVault at each stage;
- how to get a report with the course of the investigation.

Each step shows the HUB and the CLI. They work on the same data: a change in one appears in the other.

## Before you start

AKITA is installed ([Install on Windows](install.md)). The reconnaissance steps need network access; everything else works offline.

## Steps

### 0. Plan

HUB: **Case:** selector in the top bar → **+ new** → "First case: example.com". Open stage **0 Plan**, enter the question, scope, limits and hypothesis below, save.

```test
akita case new "First case: example.com"
akita plan set --question "Who operates example.com?" --scope "example.com, public registration data" --limits "public sources only; no contact with persons"
akita plan hypothesis "The domain is operated by IANA"
akita plan show
```

### 1. Reconnaissance

HUB: press **Ctrl+K**, paste `example.com`. AKITA detects a domain and suggests tools. Choose **Add to Board** for RDAP, then **Run** on the task.

```
akita suggest example.com
akita task add "Registration data" --tool rdap -p domain=example.com
akita task list                 # note the task id, e.g. t-1a2b3c
akita task run t-1a2b3c
akita board                     # the task moves to Established when the run ends
```

The RDAP record shows the domain status, its dates and the registrar; the `raw` field holds the full response. For example.com the registry lists it as a reserved IANA domain, which IANA explains on its page about example domains.

### 2. Triage

HUB: stage **2 Triage** → add `https://www.iana.org/help/example-domains` with the label "IANA: example domains" → **Collect**, reason "answers question 1; public organisational page".

```test
akita triage add https://www.iana.org/help/example-domains --label "IANA: example domains" --source "rdap result"
akita triage list
```

```
akita triage collect r-4d5e6f "answers question 1; public organisational page"
```

The decision creates the task "Preserve: IANA: example domains" in the Collection stage.

### 3. Collection

HUB: open the IANA page in a tab → right-click → "AKITA: save page HTML as evidence", then "AKITA: screenshot of the view as evidence".

CLI: run the main-text tool, or add a file you saved yourself:

```
akita tool run trafilatura https://www.iana.org/help/example-domains
akita evidence add iana-example-domains.html --source https://www.iana.org/help/example-domains
```

### 4. Preservation

HUB: **LogVault** tab → **Verify chain**; **RFC 3161 timestamp** (needs network).

```test
akita evidence list
akita evidence verify
akita log verify
```

```
akita stamp log
```

### 5. Verification

HUB: stage **5 Verification** → card of the IANA page: source **A**, information **1**, file "HTML saved from the browser; hash recorded", content "consistent with the RDAP record", verdict **verified**.

```
akita verify set <first 6+ characters of the evidence hash> --source A --info 1 \
      --file "HTML saved from the browser; hash recorded" \
      --content "consistent with the RDAP record" --verdict verified
```

### 6. Analysis

HUB: stage **6 Analysis** → **Show relation graph**; **Notebook** → new note "Who operates example.com" with the reasoning; **Plan** → hypothesis → **confirmed**.

```test
akita note new "Who operates example.com" --body "RDAP and the IANA page both name IANA as the operator."
akita graph
akita status
```

```
akita plan status h-1a2b3c confirmed
```

### 7. Report

HUB: stage **7 Report** → **Generate report**, then open `report.html`.

```test
akita report
akita log list -n 50
```

## What you have now

- a case with a plan, one hypothesis, tasks, a triage decision, evidence with hashes and a verification card;
- `report.md` and `report.html` as evidence, with the section "Investigation process (Berkeley Protocol)";
- a LogVault chain where every step above is an entry with its stage.

## Next steps

- Read the stage pages, starting with [Plan](../process/plan.md).
- [Investigate a domain](../how-to/investigate-a-domain.md) goes deeper into the infrastructure tools.
- Clean up: the practice case can stay; LogVault entries cannot be deleted, by design.
