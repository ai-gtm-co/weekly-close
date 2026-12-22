"""Recreate the standalone weekly viewer from the three controlled examples."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cases.weekly.close import example


def build():
    layout = (ROOT / "docs/weekly.html.in").read_text("utf8")
    with TemporaryDirectory() as folder:
        series = example(Path(folder) / "book.sqlite")
    raw = json.dumps(series, ensure_ascii=True, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c")
    if layout.count("__SAVED__") != 1:
        raise ValueError("Check viewer layout")
    return layout.replace("__SAVED__", raw)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="Create at a fresh destination. By default, check the reviewed copy.")
    args = cli.parse_args()
    value = build()
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as sink:
            sink.write(value)
    elif value != (ROOT / "Weekly-Close.html").read_text("utf8"):
        cli.error("Regenerate the viewer at a new destination and review the change")
    print("Three weekly editions match.")
