# How much movement can the team defend on Friday?

**Separate the reporting change.** The USD headline rose by $5,922.99. Using the opening rule gives $4,122.99 of movement. The current snapshot contributes a further $1,800 from the rule change. Keep the €75.19 open item with its owner.

## Run the first decision

From the repository root, run these commands one at a time with the [documented runtime](../README.md). They create a new folder of fictional data next to the checkout. Use an empty destination. Leave the first folder unchanged for comparison.

```sh
python -I -B -S handoff.py --init ../weekly-close-input
python -I -B -S handoff.py --folder ../weekly-close-input
```

Expect **`HOLD` (exit 3)**. Check the [first decision](example-decision.json) before interpreting a nonzero exit. The program cannot authorize an operational change.

## Change one thing

Create a second copy of the practice data.

```sh
python -I -B -S handoff.py --init ../weekly-close-second
```

Leave out the last data row in `current.csv`. Preserve the independently supplied roster and the prior snapshot.

```sh
python -I -B -S handoff.py --folder ../weekly-close-second
```

Expect **`UNVERIFIED` (exit 4)**. The current population can no longer be proven. A missing record cannot safely become a loss, a win or a zero. Obtain the row or a documented retirement. Compare the [second decision](changed-decision.json) with the first. An invalid or unverified input supplies no decision amounts.

## Take it to the owner

**Sales operations** · Include both cutoffs, rule versions, movement under the opening definition and an owner for every exception. Ask the person signing the close which series should continue next week.

Keep this note in the approved internal system. Use a reference to restricted evidence instead of copying rows into the note.

| Record | What the next person needs |
| --- | --- |
| Decision | The request, scope and action still blocked |
| Evidence | Source revision, cutoff with timezone and private reference |
| Accountability | Responsible owner, original deadline and next review time |
| Resolution | Decision, approving person, time and a way to check the result |

## Check the next cycle

Reconcile headline minus movement minus rule effect by currency. Track unresolved items beside the bridge. A zero residual can coexist with an unresolved deal.

[Map your data](bring-your-data.md) · [Operating limits](operator-guide.md) · [Return to Weekly Close](../README.md)
