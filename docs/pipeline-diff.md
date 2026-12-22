# Pipeline Diff

**What changed in the business, and what changed in the report?** Use this walkthrough when a stage definition changes between two pipeline reviews. The figures below come from the [fictional Friday close](example-decision.json).

[Weekly Close](../README.md) · [Run a close on your own files](bring-your-data.md) · [Corrections and sign-off](weekly.md)

## Reproduce the bridge

From the repository root, run this with Python 3.12.

~~~sh
python -I -B -S handoff.py --example
~~~

The example returns `HOLD` and exits with code 3. Look at `facts.by_currency_minor.USD`. Amounts are in cents. The same headline supports two valid explanations, depending on when you apply the new rule.

| Path through the two cuts | Movement | Change in scope | Headline |
| --- | ---: | ---: | ---: |
| Move the deals first, then include discovery | $4,122.99 | $1,800.00 | $5,922.99 |
| Include discovery first, then move the deals | $4,923.00 | $999.99 | $5,922.99 |

For a like-for-like answer to last Friday’s team, keep its rule fixed. New deals contributed $5,500 and resizing took away $1,377.01. Of the $5,922.99 increase, **$4,122.99** survives that comparison.

## Check the explanation before the meeting

1. Calculate `movement_old + rule_current` and `movement_new + rule_previous`. Each sum must equal `headline` within the same currency.
2. Subtract `movement_old` from `movement_new`. Do the same for `rule_current - rule_previous`. Both differences are $800.01 here. That interaction is already captured in the two paths. Adding it again would overstate growth.
3. Check `open_items` and `open_minor`. The outstanding €75.19 needs its own owner and evidence. A balanced USD bridge still leaves the close on hold.

## Hand the result to sales operations

Record the two cut times, both rule versions, the chosen path, each currency and the owner of every exception. Keep the original signed close intact when a later correction arrives. Use the [weekly procedure](weekly.md) to continue an existing review.

For a second pass, open [Review.html](../Review.html) locally and compare the three decisions. Ask which number you would take into the meeting and which exception still needs an owner.
