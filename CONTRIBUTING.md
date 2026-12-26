# Reproduce a discrepancy

For the guided workflow, use a fresh copy of main and Python 3.12. Run `python -I -B -S try_friday.py` to replay the [three fictional weeks](docs/friday.md#record-a-review) in temporary storage. Then try one change at a time in a separate fictional copy. Include the command, exit code, record number and diagnostic code. Keep file paths, source records, internal headings and ID mappings private.

For the standalone exercise, use Python 3.12. Run `python -I -B -S try_case.py` from its root. Keep the first result, then vary one input in a separate fictional copy. Record the command, changed field, expected decision, actual decision and the evidence that would reverse it. Check both a refusal and its repair. Include the original deadline, currency and scope where relevant.

Do not upload real records. The maintainer handles changes and releases. Read [safe use and reporting](SECURITY.md) before sharing any reproduction.

## Report a result you cannot explain

Include the release tag or source revision, runtime version, command with placeholder paths, expected state, actual exit code and a minimal fictional reproduction. Describe the decision that would change. Never attach customer exports, private identifiers, actual messages, access details or screenshots of live records. Follow [the security guide](SECURITY.md) for sensitive reports.
