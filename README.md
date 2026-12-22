<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Weekly Close · Separate pipeline movement from reporting rule changes.">
</picture></h1>

**Explain the change between two pipeline reviews without mixing deal movement and reporting policy.** Compare both snapshots under each definition, keep currencies separate and carry unresolved deals into the next close.

[**Use your data**](#use-your-own-data) &nbsp; · &nbsp; [Output JSON](docs/example-decision.json) &nbsp; · &nbsp; [Pipeline Diff](docs/pipeline-diff.md) &nbsp; · &nbsp; [Bridge calculation](cases/weekly/bridge.py)

| A bridge for the forecast call | What to expect |
| --- | --- |
| **Bring** | Previous and current deal snapshots, the two stage definitions and an independent control for the review population. |
| **Read** | A pipeline bridge by currency, the interaction between movement and scope, and exceptions that still need evidence. |
| **Sales operations** | Choose the reporting basis with finance. Preserve the signed close when a corrected export arrives. |

## What changed under each rule

In the fictional USD book, the headline rose $5,922.99. Under the opening rule, $4,122.99 survives the comparison.

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Created $5,500. Resized by minus $1,377.01. Movement at the opening rule is $4,122.99. Discovery adds $1,800. Fictional example.">
</picture>

[Open Review.html locally to compare three decisions](Review.html) · [Inspect the numbers](docs/result.json)

Open [Weekly-Close.html](Weekly-Close.html) from the extracted folder. Choose **Same opening rule** and follow **E-9** into the next edition.

| Question | Answer from the fictional close |
| --- | ---: |
| What changed under the original rule? | +$5,500 created, −$1,377.01 resized |
| What remains on the original basis? | +$4,122.99 |
| What came from including discovery at close? | +$1,800.00 |
| What would the new rule show in both weeks? | +$4,923.00 |

The two constant-rule measurements answer different questions. Pick a basis before discussing growth. Keep the €75.19 disappearance separate from the dollar bridge.

## Use your own data

Use Python 3.12 in the project root. Start in a private workspace with a new sibling folder. The first command creates sample files. The second reads that folder locally.

~~~sh
python -I -B -S handoff.py --init ../weekly-close-input
python -I -B -S handoff.py --folder ../weekly-close-input
~~~

Keep the original export read-only. Follow the [input map](docs/bring-your-data.md#input-map) to replace the sample files together for one authorized review. Run only the `--folder` command again. Keep the inputs and results outside Git.

**Read the result.** Compare `movement_old` with `movement_new` in each currency. Their difference is the interaction. Adding that difference again to a bridge that already reconciles will double count it.

[Operator guide](docs/operator-guide.md) · [Decision schema](docs/decision.schema.json) · [Save the decision privately](docs/bring-your-data.md#save-the-decision-privately)

## Review a folder

The folder command uses fictional inputs for this run. The headline adds $5,922.99. Under the opening rule, movement accounts for $4,122.99.

~~~sh
python -I -B -S handoff.py --example
~~~

Expect `HOLD` and exit 3. Resolve each outstanding movement in its original currency before sign-off.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## Run a Friday close

From the project root, use Python 3.12 to run the fictional case locally.

~~~sh
python -I -B -S try_case.py
~~~

The [exercise](try_case.py) checks the expected decision, a failure and its repair. Exit 0 means the checks passed. Add `--json` for the underlying figures.

## Give Friday’s exception to another person

```sh
python -B -m cases.weekly.close --demo
```

1. **nov-13** records the gap against Sales Operations. Finance acknowledges it at sign-off.
2. **nov-20** transfers the same item to Territory Operations. The original deadline of 16 November at 17:00 UTC stays attached.
3. **nov-20-b** is a separate correction. The $100 reduction leaves the earlier signed edition available for comparison.

The demo exits successfully after reproducing the holds. A missing page in a new import exits 4. Recover the full export and rerun before quoting a total.

## Run another close

Start with [two sales exports, the policy and a separate roster](docs/weekly.md). Use a new local database outside source control. Choose the time window, reporting owner, stage mapping, currency and evidence for each change. The reporting owner must sign each edition separately. A local signature records a claim and cannot authenticate the person.

[Check the SQL at deal grain](cases/weekly/control.sql) · [Understand the four measurements](cases/weekly/README.md) · [Inspect the three editions](cases/weekly/weeks)

## In the next review

Reconcile headline minus movement minus rule effect by currency. Track unresolved items beside the bridge. A zero residual can coexist with an unresolved deal.

[Compare both results and prepare the owner’s decision note](docs/decision-note.md)

Archive the decisions managers actually saw. [Forecast Backtest](https://github.com/ai-gtm-co/forecast-backtest) needs scores frozen at each selection date and outcomes that came later.

## Scope and feedback

Version 0.3.0. All worked records are fictional. See the [rights notice](LICENSE). This edition adds no project-wide open-source license. Open [Handbook.html](Handbook.html) locally to search the guides. On GitHub, HTML links display source code. Keep operational records outside the checkout. [Safe use and reporting](SECURITY.md) · [Reproduce a discrepancy](CONTRIBUTING.md)

[Files also available in Revenue Skills](docs/shared-materials.md) · [Type and illustration notices](docs/design/README.md)
