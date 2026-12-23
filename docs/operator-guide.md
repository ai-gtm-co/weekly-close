# Reconcile a weekly pipeline call

[Overview](../README.md) · [Book and SQL commands](weekly.md) · [Open the weekly viewer locally](../Weekly-Close.html)

[Map two ordinary exports](friday.md) to produce an aggregate brief and private seller queues. The standalone decision below covers one cut.

**Decision owner** — Revenue operations prepares the cut. Finance confirms the reporting basis. The assigned operator owns each exception across weeks until evidence resolves it. An acknowledgment of the report does not close an exception.

## Build the bridge yourself

Inspect [the closing rows](../cases/weekly/weeks/first/current.csv) and [stage rules](../cases/weekly/weeks/first/policy.json). Values in the CSV are integer hundredths. `4512300` means $45,123.00 on a USD row. Dates refer to the forecast window. The snapshot cutoff is a separate UTC instant.

| Deal | What changed | Why it matters |
| --- | --- | --- |
| Q-9 | Qualified value fell by $1,377.01. | This change counts under both stage rules. |
| Q-15 | $5,500 appeared with a creation reference. | New pipeline can be explained by a source event. |
| Q-11 | Discovery holds $1,800 at close. | Including this stage raises the headline without a new qualified deal. |
| E-7 | €2,100.24 moved beyond the time window. | It can leave the reported period while staying open. |
| E-9 | €75.19 disappeared. | Absence alone does not establish a loss. |

### Choose the comparison before quoting growth

- **Sales execution.** Keep the original definition fixed. $50,623.00 minus $46,500.01 equals **$4,122.99**.
- **Today’s definition.** Restate both cuts on the new basis. $52,423.00 minus $47,500.00 equals **$4,923.00**.
- **Previously reported to currently reported.** Compare $52,423.00 with $46,500.01. The headline increases by **$5,922.99**.

The two fixed-rule movements differ by $800.01. Discovery rose from $999.99 to $1,800. Counting that interaction again would double-count part of the movement.

## Repeat the close with your own files

Use a controlled copy of each [weekly folder](../cases/weekly/weeks). Supply previous and current CSVs containing the same five columns, a reporting policy and a control supplied by the steward. Include closed and out-of-window rows. Identify the true primary business unit and never convert currency implicitly.

| Checkpoint | Stop when | Recovery |
| --- | --- | --- |
| Import | A page is incomplete or an expected ID is missing. | Recover the complete extract, obtain the independent count and retry the same cut. |
| Calculate | A per-deal SQL check differs from the calculated movement. | Inspect the row and rule before considering any total. |
| Sign | The prior edition, approval fingerprint or acknowledgment is wrong. | Retrieve the original edition and obtain a current review. |
| Correct | A name already belongs to different content. | Preserve the signed original. Record a distinct edition, predecessor and reason. |

Follow [the local book procedure](weekly.md#make-a-local-book). Keep the database outside the checkout. Repeating an identical import retrieves the stored version. Never replace a signed period with a corrected file of the same name.

## Handoff example

> Qualified pipeline rose $4,122.99. The decision to include discovery explains another $1,800. Keep the unexplained €75.19 separate. Territory Operations inherited E-9 with its original 16 November deadline. Compare the later $100 reduction with the signed 20 November edition.

A private reporting packet should retain the scope, cutoff, both rules, unresolved references, owner, due time, sign-off fingerprint and any later restatement. The operational database remains authoritative when the viewer shows only the first twenty outstanding items.
