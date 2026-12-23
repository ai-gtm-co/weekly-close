# Bring your own data

[Overview](../README.md) · [Operator guide](operator-guide.md) · [Workflow contract](../workflow.json) · [Decision schema](decision.schema.json)

Have ordinary CRM exports? [Match your headings and run a weekly book](friday.md). This page covers the normalized single-cut command.

**Sales operations** · Explain the reporting change and business movement in a standalone weekly cut.

[Map the files](#input-map) · [Read the decision](#what-to-take-to-the-meeting) · [Run the supplied case](#reproduce-the-supplied-decision)

## Set up a separate folder

Use Python 3.12 from the root of a complete copy. The commands use the standard library. No service or package installation is required.

Run both lines once unchanged to practice. The first creates a new sibling folder containing fictional inputs. The second reads that folder and returns the same decision in supplied mode. A copied example is still fictional.

~~~sh
python -I -B -S handoff.py --init ../weekly-close-input
python -I -B -S handoff.py --folder ../weekly-close-input
~~~

Work in an approved private location. Keep originals read-only. Collect one complete, authorized cut and replace the examples together. Use opaque IDs wherever the contract permits. Keep credentials and unrelated records out.

## Input map

| File relative to the new folder | Example in this project |
| --- | --- |
| `control.json` | [cases/weekly/weeks/first/control.json](../cases/weekly/weeks/first/control.json) |
| `current.csv` | [cases/weekly/weeks/first/current.csv](../cases/weekly/weeks/first/current.csv) |
| `previous.csv` | [cases/weekly/weeks/first/previous.csv](../cases/weekly/weeks/first/previous.csv) |
| `policy.json` | [cases/weekly/weeks/first/policy.json](../cases/weekly/weeks/first/policy.json) |

Use a standalone initial cut with both exports, the comparison policy and an independent control. Compare the headline against movement under either fixed rule. The two decompositions must agree. The database for this summary is temporary. Use the full weekly command for a durable journal.

**Change one thing in a practice copy.** Remove one row from current.csv without changing the independent roster. The original receipt must no longer reproduce. Reacquire the export before signing.

[See the changed decision](changed-decision.json) · Expected state `UNVERIFIED`.

## What to take to the meeting

**Sales operations** — Compare `movement_old` with `movement_new` in each currency. Their difference is the interaction. Adding that difference again to a bridge that already reconciles will double count it.

Choose the comparison rule and follow up open movement in each currency before signing the cut.

| What the command checks | What the owner still needs to establish |
| --- | --- |
| Previous and current cuts | Prior close history and restatements |
| Both opening and current definitions | Source authenticity |
| Unresolved exposure by currency | Actual financial sign-off |

Read the two columns independently. They list the scope of the review and the questions outside it.

## Save the decision privately

Append `--save` and a new path outside the project to an example or folder run. For a separate receipt from the practice folder, run the line below.

~~~sh
python -I -B -S handoff.py --folder ../weekly-close-input --save ../weekly-close-decision.json
~~~

The result contains a state, an owner, the scope of the check and the next action. Completed checks also include facts and a fingerprint of the input bytes, controls, workflow and edition. A match supports repeatability. It cannot authenticate the person or system that supplied the files.

| Exit | Meaning | Owner action |
| --- | --- |
| 0 | REVIEW or successful setup | Read the evidence before approving any change. |
| 3 | HOLD | Keep the restriction in force. Follow the next action. |
| 4 | UNVERIFIED | Reacquire missing, changed or out-of-scope evidence. |
| 2 | INVALID or command error | Check the parameters, formats and output path. Ignore any incomplete output. |

Restore the complete roster, periods, stage definitions and evidence. Use the durable close workflow for a continuation.

A completed replay and a decision answer different questions. The replay can pass while the decision is HOLD. Missing evidence can also cause a parser to reject a file. Treat every nonzero status as a stop.

## Reproduce the supplied decision

~~~sh
python -I -B -S handoff.py --describe
python -I -B -S handoff.py --example
~~~

**HOLD** · The headline adds $5,922.99. Under the opening rule, movement accounts for $4,122.99.

The remaining $1,800 comes from the rule on the current cut. Under the new rule, $4,923 of movement plus $999.99 from the earlier cut gives the same headline. The $800.01 interaction explains why those paths differ. Keep the €75.19 exception in EUR.

[Inspect the fictional decision](example-decision.json). Resolve each outstanding movement in its original currency before sign-off.

## Local operating limits

- Only the named files are read from the input folder. Extra files are ignored. Use regular local files, up to 8 MiB each and 32 MiB combined. Individual engines can impose tighter limits.
- Review runs use a temporary local copy and reread the named inputs before returning facts. Use an approved temporary directory. An interrupted run can leave temporary files.
- Keep amounts in the reported currency and unit. Never add overlapping exposure across reports. A missing value is unknown.
- Keep the receipt private. It can expose commercial values even without raw rows. Recheck source freshness, permissions and earlier decisions before taking action. No command here sends, writes back to a provider or grants approval.

[Privacy and reporting](../SECURITY.md) · [Type and illustration notices](design/README.md)
