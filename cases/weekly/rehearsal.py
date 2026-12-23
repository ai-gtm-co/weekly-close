"""Reproduce three dated fictional exports from the existing close fixtures."""
import csv
from hashlib import sha256
from pathlib import Path

from .intake import CONTROL, FIELDS, SIDES, write_csv, write_json
from .movement import read_week


HEADERS = ["Record ID", "Deal stage", "Amount", "Currency", "Close date", "Owner ID"]
STAGES = {"Discovery": "discovery", "Proposal sent": "qualified", "Closed won": "won", "Closed lost": "lost"}


def templates(folder):
    folder.mkdir(mode=0o700)
    for field, labels in CONTROL.items():
        write_csv(folder / (field + ".csv"), labels, [])


def sample(root):
    names = {v: k for k, v in STAGES.items()}
    for name in ("first", "second", "correction"):
        data = read_week(Path(__file__).parent / "weeks" / name)
        folder = root / name
        folder.mkdir(mode=0o700)
        hashes = {}
        for side in SIDES:
            path = folder / (side + ".csv")
            # The control in these fixtures predates the transfer. Retain its original assignment.
            with path.open("x", encoding="utf-8", newline="") as f:
                stream = csv.writer(f, lineterminator="\n")
                stream.writerow(HEADERS)
                for deal, (stage, cents, unit, closes) in data[side].items():
                    value = f"{cents // 100:,}.{cents % 100:02d}"
                    owner = "sales-ops" if deal == "E-9" else ("rep-1" if unit == "USD" else "rep-2")
                    stream.writerow([deal, names[stage], value, unit, closes, owner])
            hashes[side] = sha256(path.read_bytes()).hexdigest()
        spec = dict(schema="pipeline-map/1", revision="map-1", confirmed=True, columns=dict(zip(FIELDS, HEADERS)),
                    stages=STAGES, grouping=",", decimal=".", aliases={}, time="calendar-date")
        profile = dict(map=spec, headers=dict.fromkeys(SIDES, HEADERS),
                       owner=HEADERS[-1], separator=",", scale="major", fixed_currency=None)
        write_json(folder / "friday.json", dict(schema="friday-plan/1", profile=profile,
                   policy=data["policy"], snapshots=hashes))
        write_json(folder / "control.json", data["control"])
