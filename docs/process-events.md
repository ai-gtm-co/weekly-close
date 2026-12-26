# Reconstruct an inbound queue

Run from Weekly Close with Python 3.12. Choose an existing private directory outside Git for each new output. The example is fictional and works offline.

~~~sh
python -I -B -S process_events.py --source cases/inbound.json --save ../events.json
python -I -B -S check_process_events.py
~~~

[The example](../cases/inbound.json) is the input contract for [the exporter](../process_events.py). A successful export exits 0. Invalid data or an existing destination exits 2. The private output contains the observation cut, so retain it alongside the input when comparing revisions.

## Read the two clocks

The `inbound-history/1` roster is fixed across the comparison. Each lead has one account, opportunity, territory, positive service requirement and completion SLA in minutes. The roster supplies demand even when an observation is absent. Use up to 40 leads, 1,000 event rows and 1 MiB. Require `fictional: true`, a single scope and opaque IDs with a type prefix and one to six digits starting above zero. Labels, unknown fields, duplicate event IDs, unlinked leads and mixed scopes fail validation.

An event has an occurrence minute and a recording minute, both in UTC with seconds set to zero. Set `as_of` to the recording cut. The `process-events/1` extract preserves rows recorded through that minute in `source`. It orders the event log by occurrence with source order breaking ties. A later recording marks an event as late. The roster must already be known at the cut. It has no separate recording clock.

A retraction points to a previously recorded event in the same scope with the same lead list and queue. Keep the original row. Append a retraction, then a new event for a replacement. A retraction cannot retract another retraction. The log keeps both rows while the active history excludes the withdrawn fact. To reproduce an earlier cut, change only `as_of` in a separate input copy.

| Recording cut on 2027-03-14 | Active meeting | Explanation |
| --- | --- | --- |
| 07:00 UTC | E12 | E3 occurred at 06:33 and is still unknown |
| 07:01 UTC | None | E15 withdraws E12 |
| 07:02 UTC | E3 | One meeting links L1 and L2 to A1 and two opportunities |

A shared meeting uses one event ID with multiple leads. Count the active event once across all objects. Its ID appears on each linked case. No fuzzy matching of distinct IDs occurs.

## Follow elapsed time

Arrival opens waiting time. Transfer records the destination queue and preserves arrival. Hold opens blocked time, approval returns to waiting, start opens service, and complete ends the interval. Meetings supply context without moving the clock. A case stays in its last observed state through the cut if still open. L4 changes queues twice. Its 50 minutes consist of 13 waiting, 27 blocked and 10 in service.

Missing observations, conflicting transitions and a mismatch with the declared service duration lower confidence. An interval with an unobserved start before completion is unclassified. Treat all low-confidence totals as provisional. Check `missing` and the event IDs under `evidence`. The consumer leaves these cases unassigned. High confidence means the observed sequence passed these checks. It cannot establish source completeness.

The extract digest covers the canonical, key-sorted JSON without the digest field. It detects drift and provides no authentication. No routing action, ownership change or approval follows from an export.
