"""Follow one exception through three fictional reviews in disposable local storage."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HOME = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def command(action, path, code, *flags):
    outcome = subprocess.run([sys.executable, "-I", "-B", "-S", str(HOME / "friday.py"),
                              action, str(path), "--json", *flags], capture_output=True, check=False)
    require(outcome.returncode == code, f"Unexpected result for {action} in {path.name}")
    data = json.loads(outcome.stdout)
    require(data["external_actions"] == 0 and data["authority"] == "none", "Check action boundary")
    return data


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve() / "book"
        command("demo", root, 0)
        issue = None
        for name, signed in (("first", "2026-11-14T09:00:00Z"), ("second", "2026-11-21T09:00:00Z")):
            week = root / name
            command("check", week, 0)
            result = command("run", week, 3)
            receipt = json.loads((week / "review/private/receipt.json").read_bytes())
            item, = receipt["open"]
            if name == "first":
                issue = item["id"], item["due"]
                require(receipt["by_currency"]["USD"]["movement_old"] == 412299, "Opening basis")
                require((week / "review/finance/close.html").read_bytes() ==
                        (HOME / "docs/friday/finance.html").read_bytes(), "Update the sample finance brief")
                print("Opening rule +4,122.99 USD. Closing rule adds 1,800.00 USD.")
            else:
                require((item["id"], item["due"]) == issue and item["owner"] == "territory-ops", "Transfer")
                print("The same EUR 75.19 question changed owners. The deadline stayed fixed.")
            flags = ["--reviewer", "finance", "--fingerprint", result["fingerprint"], "--at", signed]
            refused = command("sign", week, 2, *flags)
            require(refused.get("error") == "ACKNOWLEDGE_OPEN_ITEMS", "Review with open items")
            command("sign", week, 3, *flags, "--ack-open")
        amendment = root / "correction"
        result = command("run", amendment, 0)
        receipt = json.loads((amendment / "review/private/receipt.json").read_bytes())
        require(receipt["restatement_delta"]["USD"] == -10000 and result["open"] == 0
                and receipt["resolved"][0]["id"] == issue[0], "Correction")
        print("Proof resolved the gap. The revised USD close is 100.00 lower. The earlier edition remains intact.")


if __name__ == "__main__":
    main()
