"""Payment file conversion: CSV and a Chinese template to ISO 20022, and the bank's answers back to the user."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILE = json.loads((ROOT / "config/bank_profile.json").read_text(encoding="utf-8"))


def table(name, folder="spec"):
    with open(ROOT / folder / f"{name}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
