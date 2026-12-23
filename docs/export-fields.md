# Weekly Close export templates

Save the raw CSV files under the paths below in a private packet. In a full checkout they are already in `templates/`. The blank files contain headers only. Keep IDs as text, use UTF-8 and ISO dates, and check units before mapping. Examples are fictional.

[Required control files](bring-your-data.md#input-map) · [Review a column mapping](agent-run.md#reuse-an-export-layout)

Supply these companion files from the same review scope where applicable. `control.json`, `policy.json`

## current.csv

[Download blank CSV](../templates/current.csv) · [See populated example](../cases/weekly/weeks/first/current.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `deal_id` | Stable deal key across both cuts | `Q-9` |
| `stage` | Stage label at this cut under the supplied policy | `qualified` |
| `amount_minor` | Integer value in the currency’s minor units | `4512300` |
| `currency` | Three-letter currency code | `USD` |
| `close_date` | Expected close date at this cut | `2026-11-19` |

## previous.csv

[Download blank CSV](../templates/previous.csv) · [See populated example](../cases/weekly/weeks/first/previous.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `deal_id` | Stable deal key across both cuts | `Q-9` |
| `stage` | Stage label at this cut under the supplied policy | `qualified` |
| `amount_minor` | Integer value in the currency’s minor units | `4650001` |
| `currency` | Three-letter currency code | `USD` |
| `close_date` | Expected close date at this cut | `2026-11-19` |
