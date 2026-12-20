"""Run the test cases in spec/uat_cases.csv. Expected results were written by hand, not taken from the program."""
import csv
import io
import json
import re
import unicodedata
from datetime import datetime
from decimal import Decimal

from . import ROOT, table
from .answers import read_mt940, status_list, to_mt940
from .bank import statements, status_report
from .convert import FileStopped, convert
from .pain001 import build
from .xml import load

BASE = json.loads((ROOT / "spec/uat_base.json").read_text(encoding="utf-8"))
MORNING = datetime(2026, 12, 30, 10)


def as_file(rows, trailer):
    """A source file. The trailer comes from the case, or is correct for a single row."""
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(rows[0])
    w.writerows(r.values() for r in rows)
    w.writerow(trailer)
    return f.getvalue()


def _one(row, source):
    column = {"A": "Amount", "B": "金额"}[source]
    value = unicodedata.normalize("NFKC", row[column]).replace(",", "")
    total = value if re.fullmatch(r"-?\d+(\.\d+)?", value) else "0"
    return as_file([row], [{"A": "TRAILER", "B": "合计"}[source], "1", total])


def payment(case, given, want):
    row = {**BASE[case["source"]], **given}
    submitted = datetime.fromisoformat(case["submitted"])
    p = convert(_one(row, case["source"]), case["source"], submitted)[0]
    got = {"codes": sorted(p.errors + p.warnings)}
    for key, name in (("rail", "rail"), ("execution_date", "execution"), ("value_date", "value")):
        if key in want:
            got[key] = str(p.out.get(name))
    if "xml" in want or "absent" in want:
        data = build([p], case["source"], submitted)
        block = load(data).find(".//PmtInf")
        if "xml" in want:
            got["xml"] = {path: block.findtext(path) for path in want["xml"]}
        if "absent" in want:
            got["absent"] = [tag for tag in want["absent"] if block.find(f".//{tag}") is None]
    return got


def file(case, given, want):
    rows = [dict(BASE["A"]), dict(BASE["A"])]
    rows[0].update(given.get("change", {}))
    if "drop" in given:
        rows = [{k: v for k, v in r.items() if k != given["drop"]} for r in rows]
    sent = set(given.get("earlier", []))
    if "held_before" in given:
        convert(_one({**BASE["A"], **given["held_before"]}, "A"), "A", MORNING, sent)
    try:
        return {"codes": [sorted(p.errors) for p in convert(as_file(rows, given["trailer"]), "A", MORNING, sent)]}
    except FileStopped as stop:
        return {"stopped": stop.code}


def status(case, given, want):
    row = status_list(status_report("HCSG1", [("HCSG1-001", "A-00001", "REF1", given["status"], given["reason"])], MORNING))[0]
    return {k: row[k] for k in want}


def statement(case, given, want):
    entry = {**given["entry"], "amount": Decimal(given["entry"]["amount"])}
    opening = Decimal("1000000")
    closing = opening + (entry["amount"] if entry["mark"] == "CRDT" else -entry["amount"])
    text = to_mt940(statements([{"id": "ST1", "number": 1, "account": "0010001001", "ccy": given["ccy"], "date": "2026-12-30",
                                 "OPBD": opening, "CLBD": closing, "entries": [entry]}], MORNING))
    read_mt940(text)  # raises an error when the message does not balance
    return {"lines": [line for line in text.splitlines() if line in want["lines"]]}


def run():
    results = []
    for case in table("uat_cases"):
        want = json.loads(case["expected"])
        got = globals()[case["kind"]](case, json.loads(case["given"]), want)
        if "codes" in want and case["kind"] == "payment":
            want["codes"] = sorted(want["codes"])
        results.append({**case, "got": json.dumps(got, ensure_ascii=False), "result": "Pass" if got == want else "Fail"})
    return results
