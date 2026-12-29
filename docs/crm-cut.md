# Check the current cut against three CRM exports

Use Python 3.12 from the Weekly Close root. The check reads a standalone
[controlled packet](export-fields.md), a CRM Diff `deal-reconciliation/2` report
and a separately retained copy of the report's `sha256` value.

```sh
python -I -B -S crm_cut.py FOLDER --report REPORT --expect SHA256
```

Replace `FOLDER` with the directory containing `policy.json`, `control.json`,
`previous.csv` and `current.csv`. Replace `REPORT` with the saved JSON from
[CRM Diff in three-CRM mode](https://github.com/samuelgtm/crm-diff/blob/28074a866071173b6d8a0011816c69d6fc13dbc7/export_profiles.py).
Use the 64 lowercase hex characters retained when the reconciliation was
reviewed. This digest covers compact, sorted JSON with the top-level `sha256`
omitted. File, control and population digests serve different purposes.
Copying the value from the file under test defeats the independent check.

To verify a previously reviewed week, add `--expect-week SHA256` with the
independently retained `weekly_sha256` for that edition. It covers the normalized
book, including the prior snapshot, stage, expected close date, policy and
control data. A changed date can move a deal out of the quarter even when
the CRM balance still agrees. A different weekly digest returns `UNVERIFIED`
with `WEEK_CHANGED` (exit 4). Without this option the verifier checks the
weekly packet against its own rules and the overlapping CRM fields only.
Matching digests cannot establish whether the original facts were correct.

The verifier checks the report digest, population digest, Salesforce, HubSpot
and Zoho evidence, and the effective and observation clocks. Weekly
`policy.current` must equal `as_of`. Observations can arrive later, up to
`known_at`. The result cannot establish what was known at the weekly cutoff.

Use the same scope and canonical deal IDs as CRM Diff's coverage control.
The verifier hashes the scope and IDs locally and compares every current
row, even outside the forecast window. Each active deal must match in
currency and integer minor units. Deleted deals must be absent. Supply stages,
close dates and movement evidence independently in the weekly packet.

| JSON state | Exit | Meaning |
| --- | --- | --- |
| `REVIEW` | 0 | Current rows agree and the weekly review has no open items. |
| `HOLD` | 3 | Current rows agree but movement evidence is missing. Check `open_items` and `open_minor` by currency. |
| `UNVERIFIED` | 4 | Missing inputs, incomplete coverage, conflicting evidence or required prior history prevent comparison. |
| `INVALID` | 2 | Check the input format, schema and file access. |

The check runs in memory with no sign-off, ledger update or external action.
Use the weekly book for continuations and restatements. The report is limited
to 16 MiB. The verifier cannot authenticate the retained digest, replay raw
CRM pages, prove upstream completeness or detect shared errors in all inputs.
It does not corroborate the previous snapshot, owner assignments, stages,
close dates or reasons for entry and exit.

## Reproduce the fictional check

```sh
python -I -B -S check_crm_cut.py
```

The tests use the [fictional report](../cases/three-crm.json) and create a
temporary packet for `demo-ledger` at `2026-11-03T12:00:00Z`. D25 carries
1,250,000 USD minor units and D26 carries 800,000 EUR minor units. D27 is
deleted. When D27 appears in the previous snapshot without an exit record,
the result stays on hold for GBP 7.31 until the packet supplies evidence.
