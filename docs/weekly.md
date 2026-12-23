# Run a second Friday close

Use [the guided export workflow](friday.md) for ordinary CSVs. This page covers normalized folders and direct access to the local ledger.

A reporting owner needs to know what changed, what the team is counting and which exceptions still belong to somebody. Open [Weekly-Close.html](../Weekly-Close.html) locally for a complete rehearsal. Everything on the page comes from the [three input folders](../cases/weekly/weeks). No account or sibling project is needed.

## Compare the same pipeline under two rules

| USD calculation | Opening | Closing | Movement |
| --- | ---: | ---: | ---: |
| Qualified only on both dates | 46,500.01 | 50,623.00 | +4,122.99 |
| Qualified and discovery on both dates | 47,500.00 | 52,423.00 | +4,923.00 |
| Opening rule then closing rule | 46,500.01 | 52,423.00 | +5,922.99 |

Q-15 has a creation reference for 5,500.00. Q-9 shrank by 1,377.01. Together those explain the first row. Q-11 adds 1,800.00 when discovery enters the closing definition. It would have added only 999.99 on the opening date. The difference between the two same-rule movements is 800.01. Do not count that interaction again.

Select EUR. A 2,100.24 close slipped beyond the interval and E-9 disappeared. The second item leaves 75.19 unexplained. It belongs to sales operations, due 16 November at 17:00 UTC. In `nov-20` the owner becomes territory operations while the original deadline remains. The correction `nov-20-b` supplies evidence and reduces the USD closing figure by 100.00. The earlier signed close keeps its own value.

## Make a local book

From this repository root with Python 3.11 or later, use a new database in a private working folder. Replace `PRIVATE` with its path. All inputs below are fictional.

```sh
python -B -m cases.weekly.close --demo
python -B -m cases.weekly.close --folder cases/weekly/weeks/first --db PRIVATE/book.sqlite --json
python -B -m cases.weekly.close --db PRIVATE/book.sqlite --show latest
```

The first command is disposable. The second records an edition and exits 3 on its expected hold. Read the full queue. An independent reviewer may acknowledge publication with unresolved items only under the team's reporting rules. Substitute the printed fingerprint below. A local signature records the reviewer's assertion. It provides no proof of identity.

```sh
python -B -m cases.weekly.close --db PRIVATE/book.sqlite --sign nov-13 --reviewer finance --at 2026-11-14T09:00:00Z --fingerprint FINGERPRINT --ack-open
python -B -m cases.weekly.close --db PRIVATE/book.sqlite --folder cases/weekly/weeks/second --json
python -B -m cases.weekly.close --db PRIVATE/book.sqlite --show nov-13 --json
```

Inspect the carried record, acknowledge `nov-20` with its own fingerprint and a later review time, then load `cases/weekly/weeks/correction`. Repeating the exact same input returns the stored edition. A reused name with different content stops. Use `--show EDITION --json` to retrieve previous decisions. Save one UTF-8 JSON report or an array from the same scope, up to 32 MiB and 52 editions, for the offline viewer. The viewer displays the first 20 outstanding items. The complete report remains the source.

## Use your own cuts

Start with [first](../cases/weekly/weeks/first), [second](../cases/weekly/weeks/second) and [correction](../cases/weekly/weeks/correction) as separate directory templates. Use authorized pseudonymous data and a fresh database per scope, reporting period and source.

| File | Supplier | Check |
| --- | --- | --- |
| `previous.csv` and `current.csv` | CRM owner | One durable deal ID per cut. Use `deal_id,stage,amount_minor,currency,close_date`. Amounts are nonnegative integer hundredths up to 9,999,999,999. Use USD, CAD, EUR or GBP and YYYY-MM-DD dates. Keep the full population including closed deals. |
| `policy.json` | Reporting owner | Define UTC cuts, inclusive close-date period, stage vocabulary and the old and new inclusion sets. Keep terminal `won` and `lost` outside both. Set `synthetic` false for a permitted operating file. Supply a stable source and distinct edition and revision names. |
| `control.json` | Separate steward | Supply independent membership and page counts at both cuts. Record proven creations, exits and scope changes with references effective after the previous cut and through the current cut. Keep unexplained changes open. |
| `handoff.json` when available | Skills intake | Preserve the map revision and input digest with the other files. Pass the separately retained `normalized_digest` as `--expected DIGEST`. A missing or changed input stops import. The close recomputes every movement. |

Use short IDs up to 80 characters. Begin with a letter or digit and use letters, digits, dot, underscore and hyphen. Use UTC times with seconds and a final Z. For a normal continuation set `follows` to the latest edition. The previous cut and opening rule must reproduce that edition's closing cut and rule. For a correction keep the earlier base, supply `restates` and a short reason code, and use a new revision and edition. Never overwrite an edition to hide late evidence.

A decision cites the outstanding issue, reviewer, owner, action and proof. A current owner or the steward can transfer or decline. Only the steward can resolve an item. A handoff never restarts the clock. An empty current export cannot silently clear last week's work.

## Read it in a warehouse workflow

Use a read-only SQLite connection with JSON functions. The views preserve edition grain. Summing every edition would double-count corrections.

```sql
SELECT b.* FROM weekly_balance AS b
JOIN latest_close AS c ON c.id = b.edition
ORDER BY b.currency;

SELECT edition, deal, currency, reason, movement_minor, definition_minor, evidence
FROM movement_legs WHERE edition = 'nov-13' ORDER BY currency, deal;
```

Use `outstanding` for the work queue and `signed_editions` to reconstruct the published series. Store the database and independent control files under separate custody. Append-only triggers deter routine changes. Someone who controls the file can replace it.

A completed review exits 0, an invalid contract exits 2, a completed hold exits 3, a failed population or prior-cut check exits 4, and unavailable storage exits 5. The standalone demo exits 0 after showing the hold and repair. Reconcile every currency and resolve the source discrepancy before treating figures as decisions. The close cannot update a CRM or send a report.

The [viewer builder](weekly.py) checks the standalone page against a deterministic replay. `python -I -B -S docs/weekly.py` checks the copy without writing.
