# Can a second operator finish the quarter?

This is a fictional, offline rehearsal. A second operator inherits a missing
page, checks its recovery, then carries unresolved decisions through the last
two weekly closes. No human has been timed or assessed. No live authority,
model, support service or external action is involved.

## Start with the handoff

Use Python 3.12 and trusted local sources. Run from Weekly Close with Revenue
Skills beside it. For a different layout, append `--quarter-dir` and the path
to Revenue Skills' `examples/quarter` folder to each command. The [runner](../takeover.py)
checks the frozen manifest, register and [projection code](../quarter_views.py).
No package installation or network connection is needed.

~~~sh
python -I -B -S takeover.py --briefing
~~~

Keep the briefing private to the exercise. It includes **both sellers**.
The role selector projects rows and cannot authenticate a recipient. Use only
the selected seller view for a seller exercise. Do not give the incoming
operator the scoring section until the attempt ends.

1. Compare the W06 and W07 manager queues. Record the outgoing and incoming
   operator, oldest task, original source, age, seller, responsible desk and
   next action. Check each seller's view against the manager's rows.
2. Compare the two controller currency books. Match each missing page to
   its original cut and amount before accepting the recovery. Which holds
   remain open at W08? What restriction survives?
3. Use W11 as the starting queue. Finish W12 and W13 separately. For each,
   record the decision, retained task IDs, ages, sources, owners, next
   evidence requests and any reason to reopen a closed item. Leave any
   claim of delivery unconfirmed until separate evidence exists.

For an independently approved observation, start timing when the briefing
is ready. Stop the first clock at a correct actionable exception with its
source. Record preparation, review, retries, assistance and rework separately.
Keep incomplete attempts in the denominator. The proposed target is under
five minutes and two unaided final closes with no missed hold. Record the
edition, trial ID, conditions, elapsed seconds, answers and reviewer verdict
privately. A replay duration cannot substitute for a human observation.

## Check the answers

~~~sh
python -I -B -S takeover.py
python -I -B -S check_takeover.py
python -I -B -S takeover.py --case lost-page
python -I -B -S takeover.py --case lost-notice
python -I -B -S takeover.py --case seller-leak
~~~

The reference and [focused checks](../check_takeover.py) exit 0. The three
injected defects each exit 3. Exit 2 means invalid inputs. Restore matching
sources and repeat in a clean directory. The reference report is a review
aid. Both final business decisions remain **HOLD**.

| Checkpoint | Evidence and disposition |
| --- | --- |
| W07 | Operator-2 inherits operator-1's 21-day controller task from W04/R-17/missing-page/page-2. Seller-a retains R-17 and its opt-out. USD is missing against 12,000 expected cents. EUR matches at 9,000 cents. |
| W08 | All four restored W04–W07 pages must show 12,000 cents each. The revised price of 11,000 applies to W08. Only the missing-page task can close. |
| W12 and W13 | Notice and pricing age from 28 to 35 days, deadline from 21 to 28 and staffing from 7 to 14. The renewal desk needs the signed channel disposition and portal delivery evidence. Pricing needs a feasible quote and the queue manager needs capacity evidence. |

The drill projects six cuts using the quarter's original register, a fixed
commercial exception schedule and the frozen summary expectations. It checks
the operator-facing consequences. It does not rerun the other products or
verify a provider receipt. To inspect the complete chain separately use the
Revenue Skills quarter guide, including its W06 digest comparison and W12
readback. Never use an internal branch change as proof of notice delivery.

## Support and retirement

In `takeover-drill/1`, **verified** means the stated fictional check matched.
**Inconclusive** means required observations are absent. **Failed** means the
observed result contradicted the check. The reference has 22 verified checks
and two inconclusive findings covering operators and support. Each unresolved
critical finding keeps the named feature experimental. A passing rerun alone
cannot remove a human evidence requirement.

| Trigger | Owner and immediate response | Evidence required to resume |
| --- | --- | --- |
| Missing historical page or currency discrepancy | Controller blocks page closure and reconciles the original books manually. | Four dated originals, independent control amounts and a matching replay. |
| Lost hold, operator mismatch or reset age | Close lead freezes sign-off. Renewal desk restores the original task register. | Compare W11, W12 and W13 task IDs, sources, ages, owners and dispositions. |
| Foreign seller row or missing restriction | Access controller stops every affected export. Keep the manager queue restricted. | Recheck both projections, including tasks, oldest item and opt-out. Obtain independent clearance. |
| Unknown edition or failed recovery | Service owner preserves the evidence and returns to the last reviewed edition with its matching inputs. | Record runtime, manifest digest, command, exit, failed check, observed state and reviewer disposition. |

At the first critical failure disable the affected path and use the
[manual close procedure](operator-guide.md). Keep original receipts and
separate corrected editions. Retire a preview path if a second clean rehearsal
still reproduces the failure after repair, or if the accountable owner cannot
maintain the evidence at the next review. Retain a readable history and the
prior working method. Reintroduction requires a new reviewed edition, passing
failure cases and independent acceptance. No automatic promotion or rollout.

## Proposed July–September 2027 investment register

These are planning choices. The effort ceilings are proposals. No time savings
or adoption have been measured. Review in order and leave lower priorities
deferred if a safety check fails.

| Review date and owner | Baseline and proposed work | Acceptance evidence | Stop or fallback |
| --- | --- | --- | --- |
| July 16 · close lead | Compare the manual checklist with the briefing. Allow two staff-days for a consented second-operator trial. | Record every attempt, time to first exception, both final closes, assistance and misses. Require under five minutes and both closes unaided with zero misses. | Any missed hold stops expansion. Keep paired manual sign-off if evidence is incomplete. |
| August 13 · service owner | Replace reliance on the original maintainer with a second-maintainer rehearsal. Allow one staff-day. | Independently reproduce all three faults, identify each owner and restore the clean reference without discarding history. | Stop on any incorrect clearance or unresolved incident. Keep the current maintainer and manual escalation. |
| September 10 · access controller | Compare manual seller review with field-by-field checks. Allow two engineering days for nested leakage and restriction cases. | Retain separate results for both sellers at all six cuts. Require zero foreign fields and zero lost opt-outs in new and existing cases. | A single disclosure or missed restriction suspends exports. Retain restricted manager review. |
| September 24 · controller | Compare manual page reconciliation with automatic carry-forward on four paired fictional closes. Cap preparation at two staff-days. | Record review and rework minutes per cut, misses and deadline breaches. Seek 20% lower median review time with no quality regression. | Retire added automation on a quality regression or no measured improvement. Keep the manual books. |
