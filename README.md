<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Weekly Close · Separate $4,122.99 of pipeline movement from a $1,800 reporting change. Fictional example.">
</picture></h1>

[**Start here**](#run-a-friday-close) &nbsp; · &nbsp; [Pipeline Diff](docs/pipeline-diff.md) &nbsp; · &nbsp; [Compare two decisions](docs/decision-note.md) &nbsp; · &nbsp; [Use your data](docs/bring-your-data.md) &nbsp; · &nbsp; [Operator guide](docs/operator-guide.md) &nbsp; · &nbsp; [Close procedure](docs/weekly.md) &nbsp; · &nbsp; [Offline walkthrough](Review.html)

**Pipeline grew by $5,922.99. How much survives last Friday’s reporting rule?** Compare the same deals under both rules, carry unresolved records forward and keep the signed numbers when a correction arrives.

## Run a Friday close

Extract the whole ZIP or clone the repository. From its root, run the example with Python 3.12. No packages, keys or account needed.

~~~sh
python -I -B -S try_case.py
~~~

The [exercise](try_case.py) checks the expected decision, a failure and its repair. Exit 0 means the checks passed. Add `--json` for the underlying figures.

## What changed under each rule

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Created $5,500. Resized by minus $1,377.01. Movement at the opening rule is $4,122.99. Discovery adds $1,800. Fictional example.">
</picture>

*Fictional data.* [Open Review.html locally to compare three decisions](Review.html) · [Inspect the numbers](docs/result.json)

Open [Weekly-Close.html](Weekly-Close.html) from the extracted folder. Choose **Same opening rule** and follow **E-9** into the next edition.

| Question | Answer from the fictional close |
| --- | ---: |
| What changed under the original rule? | +$5,500 created, −$1,377.01 resized |
| What remains on the original basis? | +$4,122.99 |
| What came from including discovery at close? | +$1,800.00 |
| What would the new rule show in both weeks? | +$4,923.00 |

The two constant-rule measurements answer different questions. Pick a basis before discussing growth. Keep the €75.19 disappearance separate from the dollar bridge.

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

## Review a folder

The headline adds $5,922.99. Under the opening rule, movement accounts for $4,122.99. This is the fictional input for the folder command.

~~~sh
python -I -B -S handoff.py --example
~~~

Expect `HOLD` and exit 3. Resolve each outstanding movement in its original currency before sign-off.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## In the next review

Reconcile headline minus movement minus rule effect by currency. Track unresolved items beside the bridge. A zero residual can coexist with an unresolved deal.

[Compare both results and prepare the owner’s decision note](docs/decision-note.md)

## Scope and feedback

Version 0.3.0. All worked records are fictional. See the [rights notice](LICENSE). This edition adds no project-wide open-source license. Open [Handbook.html](Handbook.html) locally to search the guides. On GitHub, HTML links display source code. Keep operational records outside the checkout. [Safe use and reporting](SECURITY.md) · [Reproduce a discrepancy](CONTRIBUTING.md)

[Files also available in Revenue Skills](docs/shared-materials.md) · [Type and illustration notices](docs/design/README.md)
