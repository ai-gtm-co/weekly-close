<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Weekly Close · Separate pipeline movement from reporting rule changes.">
</picture></h1>

**How much of this week’s pipeline change would survive last week’s rules?** Bring two CRM exports. Leave with a bridge for finance, a private queue for each owner and a record of what changed when a correction arrived.

```sh
python -I -B -S handoff.py --example --brief
```

**HOLD (3).** USD pipeline grew by $5,922.99. Keeping the earlier rule explains $4,122.99 of that change. A separate €75.19 item still needs an owner decision. Run locally with Python 3.12.

**Try with a coding agent**

> Explain the weekly change under each reporting rule. Keep currencies separate, reconcile the opening and closing amounts and give me a private list of records whose disappearance still needs an explanation.

With two raw exports, [inspect changes by deal](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/week.md) before preparing the controlled close. With just one, [prepare the pipeline call](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/pipeline-call.md).

[Agent starter](docs/starter.md) · [CSV templates](docs/export-fields.md) · [Map exports and run an agent review](docs/agent-run.md) · [Compare runs](docs/agent-run.md#compare-two-reviews)

[**Use your exports**](#use-your-own-data) &nbsp; · &nbsp; [Try the example](#try-the-friday-close) &nbsp; · &nbsp; [Read the operating guide](docs/friday.md) &nbsp; · &nbsp; [Inspect the calculation](cases/weekly/movement.py)

## What goes into the forecast call

The fictional USD headline rose **5,922.99**. Using the opening rule for both dates explains **4,122.99**. The team started counting discovery at close, adding **1,800.00**.

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Created $5,500. Resized by minus $1,377.01. Movement at the opening rule is $4,122.99. Discovery adds $1,800. Fictional example.">
</picture>

The EUR book has a different problem. A deal slipped past quarter end and another **€75.19** disappeared from the file. The bridge balances. The missing record still needs an owner and evidence.

| Reader | What they receive | Decision |
| --- | --- | --- |
| Finance | [Aggregate brief](docs/friday/finance.html) and [numbers by currency](docs/friday/bridge.json) | Choose a consistent reporting basis and check exclusions. |
| Sales operations | One private CSV per owner, with the original deadline and a stable reference | Find an exit, transfer or matching key before calling a missing deal lost. |
| Data team | A [confirmed map](docs/friday/friday.json), source record numbers, deal-level movements and an edition fingerprint | Reproduce the review, correct a source and explain the difference. |

## Can finance use this week’s movement?

Fictional replay with one change to the input.

| Current export | Roster matched | One row missing |
| --- | --- | --- |
| USD headline change | +$5,922.99 | Unknown |
| EUR still open | €75.19 | Unknown |
| Review | [HOLD](docs/example-decision.json) | [UNVERIFIED](docs/changed-decision.json) |

Under the current rules, deal movement accounts for $4,923 of the USD change. If an expected row disappears, recover the snapshot before explaining movement.

[Reproduce the change](docs/bring-your-data.md) · [Copy an agent prompt](docs/starter.md) · [See the pipeline route](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/routes.md#pipeline)

## Reconcile movement before the forecast call

**Bring these records.** Two opportunity snapshots with stable IDs, plus the rule versions and independent controls. [Field map](docs/bring-your-data.md#input-map) · [Next review](https://github.com/ai-gtm-co/forecast-backtest)

From this checkout, use Python 3.12. Create `../packets` once in a private folder outside Git. The first command creates a fictional packet. [Preflight](docs/agent-run.md#check-the-packet-before-review) checks the inputs. The last command checks that the same files reached the decision.

~~~sh
python -I -B -S agent.py init ../packets/weekly-close
python -I -B -S agent.py preflight ../packets/weekly-close --save ../weekly-close-ready.json
python -I -B -S agent.py run ../packets/weekly-close --expect ../weekly-close-ready.json --save ../weekly-close-decision.json
~~~

**Expected result · `HOLD`.** One item worth €75.19 remains unresolved. Separate changes in definitions from deal movement before explaining the headline. A business hold exits with code 3.

For a real review, build a separate packet from one authorized export set. Replace every sample file together and use fresh output names. The required paths inside `weekly-close/` are `control.json`, `current.csv`, `policy.json`, `previous.csv`.

Have a retained three-CRM reconciliation? [Check the current roster, amounts and currencies](docs/crm-cut.md) against the controlled packet. Missing movement evidence still keeps the close on hold.

<details>
<summary>Open this review in Revenue desk</summary>

Use the matching [Revenue Skills installation](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/team.md) alongside this checkout. Start here, then switch into the sibling directory.

~~~sh
cd ../revenue-skills
python -I -B -S gtm.py workspace ../packets --out ../weekly-close-cut
python -I -B -S gtm.py run-all ../weekly-close-cut --exports ../packets --only weekly-close --out ../weekly-close-checks
python -I -B -S gtm.py dashboard ../weekly-close-cut --run ../weekly-close-checks --out ../weekly-close-desk.html
~~~

Open the local HTML file and select **Reviews** for the finding, next step and reviewer. Keep `weekly-close-checks/run.json` with the source cut. The [complete forecast review](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/team.md#forecast) requires the other packets too.

</details>

## Use your own data

Use **the current main branch**, Python 3.12 and a private local folder. Extract the entire project. HTML links on GitHub show the source. Open the files on your computer to use the tools. No installation, service or CRM credentials are needed.

1. Put two authorized exports in a new private week folder outside the project. Keep the names `previous.csv` and `current.csv` or [pass the original paths](docs/friday.md#use-the-original-filenames).
2. Open [Start.html](Start.html) locally. Choose both files and check the field suggestions, amount scale, time convention and stage rules. Save `friday.json` beside your exports.
3. Obtain the [independent controls](docs/friday.md#verify-the-population) and run the command from the project root. Replace the example folder with yours.

~~~sh
python -I -B -S friday.py run ../quarter/week-1
~~~

Open `review/finance/close.html`. Check `review/private/dispatch.csv` before routing a single owner’s file. Keep the complete review private. If controls are absent you get an **exploratory preview** without a ledger entry or sign-off. Conflicting controls stop the comparison.

**Coming back next Friday?** [Start from the last reviewed week](docs/friday.md#run-the-next-week) with one new export. Carry the closing rule, unresolved owners and original deadlines. Supply fresh controls before review.

[Blank export header](docs/friday/export.csv) · [Control templates](docs/friday/control) · [Supported inputs and limits](docs/friday.md#check-the-fields) · [Corrections and carryover](docs/friday.md#run-the-next-week)

## Try the Friday close

These commands create a fictional three-edition book in a new sibling folder and run the first cut.

~~~sh
python -I -B -S friday.py demo ../friday-lab
python -I -B -S friday.py run ../friday-lab/first
~~~

Expect `HOLD` and exit 3. Open `../friday-lab/first/review/finance/close.html` and compare the USD rows. In `review/sellers/queue-001.csv`, look for the outstanding EUR item. [Follow its transfer and the USD correction](docs/friday.md#record-a-review).

| USD basis | Opening | Closing | Movement |
| --- | ---: | ---: | ---: |
| Qualified on both dates | 46,500.01 | 50,623.00 | +4,122.99 |
| Qualified and discovery on both dates | 47,500.00 | 52,423.00 | +4,923.00 |
| Opening rule then closing rule | 46,500.01 | 52,423.00 | +5,922.99 |

The two constant-rule changes differ by **800.01**. That interaction is already reflected in the bridge. Adding it again would overstate the headline.

## Choose an entry point

| When you have | Where to start |
| --- | --- |
| Ordinary exports and a question from finance | [Local mapper](Start.html) · [Run guide](docs/friday.md) · [Command contract for agents](docs/friday/command.json) |
| A normalized folder for a single decision | [Use the standalone input contract](docs/bring-your-data.md) · [Decision schema](docs/decision.schema.json) |
| A prepared book or warehouse | [Ledger and read-only SQL views](docs/weekly.md) · [Independent SQL check](cases/weekly/control.sql) |
| A few minutes to explore the math | [Compare both rules locally](Weekly-Close.html) · [Explore three decisions](Review.html) · [Pipeline Diff](docs/pipeline-diff.md) |
| A discrepancy to investigate | [Replay the three editions](try_friday.py) · [Reproduce a discrepancy](CONTRIBUTING.md) |

For a normalized sample, `python -I -B -S handoff.py --example` returns the same unresolved item. The operating commands record local decisions only. A review cannot update a CRM, contact a seller or authenticate a person.

## Scope and feedback

All published records are fictional. Version 0.4.0 includes the guided import and the weekly review book. Read the [MIT license](LICENSE) and [safe use guide](SECURITY.md). See the [scope and exclusions](NOTICE.md).

[Search the handbook locally](Handbook.html) · [Files also available in Revenue Skills](docs/shared-materials.md) · [Type and illustration notices](docs/design/README.md)
