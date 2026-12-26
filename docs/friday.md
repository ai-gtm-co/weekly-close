# Run the close from two CRM exports

A sales operations lead can prepare a local review without editing JSON. Finance gets totals. Sellers get only the rows assigned to them. The engineer can trace a change back to both source records.

[Overview](../README.md) · [Open the mapper locally](../Start.html) · [Example finance copy](friday/finance.html) · [Command contract](friday/command.json) · [Calculation](../cases/weekly/movement.py)

## Set up a private book

Use Python 3.12 with its standard library and a recent desktop browser. Use a trusted local computer, an approved private location and the complete extracted project. Open the page directly from disk. No web server is needed.

Use one book folder per scope, source and reporting window. Create an empty private folder called `quarter` beside the project, then run this from the project root to make a new week with blank control files.

~~~sh
python -I -B -S friday.py templates ../quarter/week-1
~~~

If a steward supplies a complete `control.json` instead, make the empty week folder yourself and omit the templates command. To inspect exports without coverage, also start with an empty week. An incomplete control folder stops the run.

~~~text
quarter/
  book.sqlite                 created after the first controlled import
  week-1/
    previous.csv              opening export
    current.csv               closing export
    friday.json               saved by Start.html
    control/                  supplied by an independent steward
      coverage.csv
      previous.csv
      current.csv
      events.csv              optional
      decisions.csv           optional
    review/                   created by the command
  week-2/
~~~

Do not use shared download locations, synchronized source folders or the project directory for private files. Protect the parent directory and every copy. Choose a fresh week each time. A file in a browser download list may need to be moved to approved storage, with duplicate copies handled under your retention policy.

## Check the fields

Use complete snapshots from the same source and population. Include closed, out-of-window and newly created deals. A filtered open-only report cannot tell you which deals closed. Use stable, pseudonymous keys and only authorized columns. Preserve the source files unchanged.

Open [Start.html](../Start.html) in the extracted project. Select both files, their separator and **First close**. Review the suggested columns. The shared headings can appear in different positions. Extra columns stay out of the calculation. Headers and stage labels are stored privately in the plan.

| Field | Confirm before using the numbers |
| --- | --- |
| Deal ID | One stable key per cut. Keep leading zeros. Use 1 to 80 letters, digits, dots, underscores or hyphens. Start with a letter or digit. Duplicates hold back every copy. |
| Stage | Match exact labels. Choose both rules, opening only, closing only, neither, won or lost. Assign a stable lowercase stage code. Synonyms need the same code and inclusion. |
| Amount | Choose major units with up to two decimals or integer hundredths. Choose decimal and grouping marks explicitly. Use nonnegative values up to 99,999,999.99. No rounding, currency symbols or inferred scale. |
| Currency | USD, EUR, GBP or CAD. If no currency column exists, explicitly confirm one currency for both cuts. No exchange rates are applied. |
| Close date | ISO calendar dates, day-first or month-first slash dates, or timestamps with explicit offsets converted to their UTC date. Use calendar dates for business dates that must keep their local day. |
| Owner ID | Optional opaque key. A new disappearance uses the opening owner and a new arrival uses the closing owner. A blank or omitted ID uses the default owner. Subsequent changes require a recorded transfer. |

Files can use UTF-8 with or without a byte order mark, comma, semicolon or tab delimiters, quotes and embedded line breaks. Limit each cut to 32 MiB, 100,000 deal records and 256 unique headings. The mapper supports up to 256 stage labels. Keep each field within 131,072 characters and plans within 1 MiB. For very large populations choose a smaller independently controlled scope. Never split one comparison across arbitrary files and add the results.

**Set the dates.** Use UTC for the two observation times and evidence deadline. Close dates use an inclusive business window. Each rule needs an included open stage. Save the approved plan in that private week as `friday.json`. The plan binds the exact source bytes. Even a resaved file with different line endings requires confirmation.

## Repair a rejected record

Run `python -I -B -S friday.py demo ../friday-lab` once to create three small fictional weeks. Choose the two CSVs in `../friday-lab/first` in the mapper. This is the opening file’s unmodified header and first data record.

~~~csv
Record ID,Deal stage,Amount,Currency,Close date,Owner ID
Q-9,Proposal sent,"46,500.01",USD,2026-11-19,rep-1
~~~

Choose major units, an ISO date and a point as the decimal mark. Leave grouping at **None**. Opening record 2 now fails the amount check. Change grouping to **Comma**. The same row passes as 4,650,001 hundredths. Preserve the amount in the export. The eight records across the two cuts now pass field checks.

Map `Proposal sent` to `qualified` in both rules and `Discovery` to `discovery` in the closing rule. The [prepared plan](friday/friday.json) also reserves the two terminal codes. The supplied practice plan and evidence are ready to run. Keep them unchanged and use a fresh location for any practice mapping you save.

CSV record numbers include the header as 1. A quoted field containing a line break still occupies a single record. Record numbers marked `previous_roster` or `current_roster` refer to the ID list with the same header convention, including when the IDs came from a JSON array.

## Verify the population

A separate steward supplies the roster and coverage for each cut. They must use the same scope, times, edition and ID space. Their process must be independent of the snapshots being checked. A copy of either export’s ID column cannot establish completeness. A local steward key is an assertion by the operator.

| Template | What to supply |
| --- | --- |
| [coverage.csv](friday/control/coverage.csv) | Two rows. Use `previous` and `current`. Give the exact UTC cut, scope, edition, one steward, lowercase `true` and matching positive expected and received page counts. |
| [previous.csv](friday/control/previous.csv) and [current.csv](friday/control/current.csv) | Under `control` only. One column named `id` with every expected key exactly once. An independently confirmed empty cut has the header alone. |
| [events.csv](friday/control/events.csv) | Optional evidence for a deal seen on one side only. Use `created` or `scope_in` for a new arrival, `exited` or `scope_out` for a disappearance. Reference an event effective after the opening cut through the closing cut. |
| [decisions.csv](friday/control/decisions.csv) | Optional transfer, decline or resolution of a prior issue. Keep evidence references short and opaque. Keep notes and documents in the approved source system. |

Control templates use comma delimiters regardless of the export format. For a single-file control use one expected and received page only when the steward can establish that it really is the full population. A separate [close-control/1 file](../cases/weekly/weeks/first/control.json) is also accepted. Supply one control format per week.

The fictional coverage rows below correspond to the first example. Never reuse them for an operating book.

~~~csv
cut,scope,edition,at,steward,complete,pages_expected,pages_received
previous,north,nov-13,2026-11-06T18:00:00Z,finance,true,1,1
current,north,nov-13,2026-11-13T18:00:00Z,finance,true,1,1
~~~

## Use the original filenames

The default filenames are `previous.csv` and `current.csv`. To preserve other filenames, pass both paths to both commands. Keep the originals outside the project. The field map and controls stay in the private week folder.

~~~sh
python -I -B -S friday.py check ../quarter/week-1 --previous "../source/Opening export.csv" --current "../source/Closing export.csv" --json
python -I -B -S friday.py run ../quarter/week-1 --previous "../source/Opening export.csv" --current "../source/Closing export.csv"
~~~

The first command checks file bindings, rows, control membership and event evidence. Only the run checks the ledger and reconciles the financial bridge. Add `--json` for all record diagnostics. A rejected row prevents a partial total. Ambiguous rows count once even when they have several issues. Keep all original inputs for investigation.

| Exit | Result | Next action |
| --- | --- | --- |
| 0 | STAGED, CHECKED or REVIEW | Setup and input checks have no financial decision. REVIEW is ready for independent review. Inspect `signed` separately. |
| 2 | INVALID | Correct the field map, file structure or command. Use a fresh output if one already exists. |
| 3 | HOLD | A real queue exists. Investigate the outstanding questions even after an acknowledged review. |
| 4 | EXPLORATORY or UNVERIFIED | No controls gives only `preview/close.html` and aggregate JSON on run. Conflicting coverage, changed bytes or incompatible history stop the close. No new review is published. |
| 5 | UNAVAILABLE | Check file permissions and the database location. If a ledger entry survived an interrupted write, identical inputs can reproduce it in a fresh week folder under the same parent. |

## Read the three outputs

**Finance.** Open `review/finance/close.html`. The first table compares the currencies without summing them. For each currency use opening balance plus movement under the opening rule plus the rule effect at close. The result must equal the closing balance. The second same-rule view reprices both cuts using the final rule. The gap between those movements is the interaction. The aggregate omits deal, owner and stage labels. Small groups and financial totals can still be sensitive.

**Owners.** Use `review/private/dispatch.csv` to find the correct file in `review/sellers`. Verify the current assignment before giving a recipient their own file. The numbers in the filenames are local to that run. Use the issue key for follow-up. Each row shows its opening time, age in whole days, original deadline, amount, currency and evidence request. Exposure uses the largest eligible value across the four measurements for that issue. It can include earlier gaps and is separate from the change in pipeline.

**Engineering.** Use `review/private/trace.csv` to join the deal and currency to both original record numbers. Each leg has one movement reason, the four valuations, proof key and before and after fields. A currency change has two legs. Membership evidence takes precedence, then currency, terminal stages, window crossings, other stage changes and amount changes. Simultaneous field changes share a leg. Use `receipt.json` for the full decision history and `manifest.json` for input digests, queue counts, file hashes and the exact edition fingerprint. The normalized `cut` directory is compatible with the [ledger command](weekly.md). Keep the entire private directory restricted.

## Record a review

Run the first example if you have only staged the practice files. If you already ran it, use its original terminal output or private manifest.

~~~sh
python -I -B -S friday.py run ../friday-lab/first
~~~

The fictional USD increase is 5,922.99, including a 1,800.00 rule change. The EUR disappearance remains unresolved. Replace `FINGERPRINT` with the exact value returned by this run. The acknowledgment below is part of the fictional rehearsal. In a real review an authorized person must decide whether open cases can be acknowledged at all.

~~~sh
python -I -B -S friday.py sign ../friday-lab/first --reviewer finance --at 2026-11-14T09:00:00Z --fingerprint FINGERPRINT --ack-open
python -I -B -S friday.py run ../friday-lab/second
~~~

A signed hold still exits 3. Run each line separately. The reviewer cannot be the source, default owner or an owner of an open case. The command checks the review files, records a local acknowledgment in the ledger and writes a separate `reviewed` finance copy. It cannot verify the identity of the person typing a key. Keep any independent approval evidence separately.

## Run the next week

**Continue from one new export.** Use this shortcut when the reporting window, pipeline rules, column order and units are unchanged. After reviewing the fictional first week, run this before recording the second close. Choose a new sibling folder for the result.

~~~sh
python -I -B -S friday.py next ../friday-lab/draft --from-week ../friday-lab/first --current ../friday-lab/second/current.csv --edition nov-20 --revision book-2 --cut 2026-11-20T18:00:00Z --due 2026-11-23T17:00:00Z
python -I -B -S friday.py check ../friday-lab/draft
~~~

The command checks the last review and the prior closing export. Supply --opening with that exact file if you kept it elsewhere. It carries the closing rule into the new opening rule, saves both snapshots in the new folder and lists each open issue with its original owner and deadline in carryover.csv. A new due date applies to newly opened questions. This step never signs or amends a close.

Check the new plan and supply fresh control evidence. Until then, check reports EXPLORATORY and exits 4. Use a single folder for the actual new edition. For changed stage meanings, scope or layout, take the guided path below. A new reporting window needs its own book.

Start another private week under the same parent. Choose **Next week** in the mapper and select the prior `review/private/friday.json`. The last cut and closing rule become the next opening basis. Confirm both new files. Review any new stage labels and revise the map key if a field, header or convention changed. The ledger compares the normalized opening rows with the prior closing rows. The previous edition must be reviewed before a new week.

The fictional second cut transfers the same issue to territory operations. The deadline remains 16 November at 17:00 UTC. A current owner or steward can transfer with a new owner and proof. A decline keeps the old owner. Only the steward can resolve with proof. A new export alone never closes an existing question.

Use the second fingerprint here. The correction preserves that signed edition.

~~~sh
python -I -B -S friday.py sign ../friday-lab/second --reviewer finance --at 2026-11-21T09:00:00Z --fingerprint SECOND_FINGERPRINT --ack-open
python -I -B -S friday.py run ../friday-lab/correction
~~~

For an operating correction choose **Correct the last cut**. Keep the earlier base and clocks. Supply a new edition, source revision and reason key. The example moves the USD close from 7,475.00 to 7,375.00. Check `review/private/corrections.csv` for the changed leg, `decisions.csv` for the resolved issue and the private receipt for the reason. The original report remains available. Corrections apply to the latest edition only.

[Read the ledger and SQL views](weekly.md) · [Source reconciliation](../cases/weekly/movement.py) · [Privacy and retention](../SECURITY.md)
