# Did the pipeline grow, or did the definition change?

**Use this calculation to separate same-rule movement from a definition change.** Evaluate both snapshots under both rules. Keep each opportunity in the union, including those present in only one cut.

| Run | Use when | Inspect |
| --- | --- | --- |
| Single-currency calculation below | You want to inspect the mechanics or verify a USD-only extract. | [Deal bridge](bridge.py) · [Independent SQL control](control.sql) |
| [Close with a private folder](../../docs/bring-your-data.md) | You have a close population, currency controls and a previous and current export. | [Pipeline Diff](../../docs/pipeline-diff.md) · [Close editions](weeks) |

A reporting rule can change which movements qualify. Walk from opening to closing totals along one path at a time. The interaction explains the difference between paths.

From the checkout with Python 3.11+ and SQLite 3.37+, run the first two commands. The third is a deliberate hold with exit 3.

```sh
python -B -m cases.weekly
python -B -m cases.weekly --json --out weekly-review.json
python -B -m cases.weekly --filtered
```

The first command prints a meeting note. Add `--out weekly.txt` for a new UTF-8 file. The JSON export includes the per-deal calculation and both paths. Keep both files private. An existing destination is never overwritten.

| Same two deals | 6 Nov | 13 Nov | Movement |
| --- | ---: | ---: | ---: |
| Qualified only | $12,000 | $10,000 | −$2,000 |
| Also include discovery | $15,000 | $18,000 | +$3,000 |

The dashboard switched rules at the second observation. D17 lost $2,000 on a comparable basis. D42 contributed $8,000 when discovery entered the final total. The headline increase is $6,000. Switch first and D42 would already contribute $3,000 on 6 November. Comparable movement would then be $3,000. Both paths account for the same $5,000 interaction between time and definition. Adding it again would double count. Ask the reporting owner which rule belongs in the continuing series before describing growth.

## Bring a permitted export

Work in a private directory outside version control. Copy the [manifest](fixture/case.json), remove the optional `invalid_previous` entry and set `synthetic` to false for a real comparison. Define both sets of included stages and the common inclusive close window. Retain the case ID, which identifies this v1 contract. Old applies at the previous UTC observation and new at the current one. These are two observation points. An exact midweek rollout date is unknown unless supplied separately.

Supply two differently named UTF-8 files with the [exact CSV header](fixture/previous.csv). Keep one row per stable pseudonymous deal per snapshot. Use integer USD cents from 0 to 9,999,999,999. Match stage labels against the declared vocabulary. Date fields are calendar dates. Set the independent source counts and completeness assertions before comparing. Run `python -B -m cases.weekly --folder PATH`. Never upload exports. The output contains deal IDs and financial data.

This paired-cohort tool requires identical deal IDs across complete, all-stage snapshots. A filtered population, count mismatch or swapped key produces a hold and **no decomposition**. Request both complete snapshots. An invalid unit, duplicate key, unknown field or failed SQL control stops with exit 2. The tool cannot detect an upstream omission common to both files and both source counts. Require the source owner's confirmation. For genuine arrivals, losses, disappearances or currency movement, use the ordinary pipeline bridge with a single agreed definition.

## Independent control

[Python](bridge.py) values each deal under both rules. [SQLite](control.sql) joins two flags per declared stage to a unique snapshot key, pivots four cells at deal grain and computes the interaction in the opposite direction. Any row disagreement stops the report, even when the aggregate still matches. No activity join is permitted. The local implementation materializes both snapshots plus the trace in memory, up to 100,000 deals per export. Large-volume cost is unmeasured. Read the [receipt schema](../../contracts/weekly-review-1.schema.json).

Run `python -B -m unittest cases.weekly.test_weekly` to check the [original synthetic expectations](fixture/expected.json), date boundaries, malformed inputs, a filtered negative and an offsetting penny error. The five fixture files are the unchanged synthetic weekly-definition-change-v1 exercise. The calculator never loads the expected answers.
