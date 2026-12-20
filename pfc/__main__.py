"""Commands: demo, uat, book, schemas, samples."""
import csv
import hashlib
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from decimal import Decimal

from . import ROOT, table
from .answers import read_mt940, status_list, to_mt940
from .bank import process
from .convert import convert
from .pain001 import build
from .xml import MESSAGES, errors

OUT = ROOT / "out"
FILES = [("A", "samples/erp_export.csv", datetime(2026, 12, 30, 10, 30)),
         ("B", "samples/shanghai_template.csv", datetime(2026, 12, 30, 14, 10))]
# Unaltered copies of the ISO 20022 schemas in an open-source package, fixed to one version
SCHEMA_SOURCE = "https://raw.githubusercontent.com/phoughton/pyiso20022/cfb785fcc5174b09adee1419eb83743c85c79398/xsd/"
SCHEMAS = {
    "payments_initiation/pain.001/pain.001.001.09.xsd": "de038b373e47b0077b1832ddd81f4b2f1eb25d35721f62da1e38b7f5a09fda24",
    "payments_initiation/pain.002/pain.002.001.10.xsd": "2f9f8d0e9891fa9f31ccf0576397afe501614384d688ae6e43ba694b3d24b0cf",
    "cash_management/camt.053/camt.053.001.08.xsd": "338e9cb0c9989b5181802a7b773eece070d6815fc9d6483ac0579117bc24ccba",
}
MEANING = {r["code"]: r for r in table("error_codes")}


def save(name, rows):
    with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def run_files():
    """Both source files through the whole round trip."""
    sent_before, checked, xml = set(), {}, {}
    for source, path, submitted in FILES:
        checked[source] = convert((ROOT / path).read_text(encoding="utf-8-sig"), source, submitted, sent_before)
        xml[source] = build(checked[source], source, submitted)
    reports, statement = process(xml.values())
    answers = [row for r in reports for row in status_list(r)]
    return checked, xml, reports, answers, statement, to_mt940(statement)


def match(checked, answers, mt940):
    """Every accepted payment must be on the statement once, with the same amount; a rejected one must not be there."""
    booked = {}
    for m in read_mt940(mt940):
        for e in m["entries"]:
            booked.setdefault(e["eref"], []).append(-e["amount"])
    status, rows = {a["pay_ref"]: a["status"] for a in answers}, []
    for p in (p for group in checked.values() for p in group if p.status == "SENT"):
        want = [p.out["amount"]] if status.get(p.ref) == "Accepted" else []
        rows.append({"pay_ref": p.ref, "ccy": p.out["ccy"], "amount": p.out["amount"], "bank_status": status.get(p.ref, "No answer"),
                     "booked": "; ".join(map(str, booked.get(p.ref, []))), "result": "OK" if booked.get(p.ref, []) == want else "CHECK"})
    return rows


def demo():
    OUT.mkdir(exist_ok=True)
    checked, xml, reports, answers, statement, mt940 = run_files()
    for (source, data), report in zip(xml.items(), reports):
        (OUT / f"pain001_{source}.xml").write_bytes(data)
        (OUT / f"pain002_{source}.xml").write_bytes(report)
    (OUT / "camt053.xml").write_bytes(statement)
    (OUT / "statement.mt940").write_text(mt940, encoding="ascii")
    everyone = [p for group in checked.values() for p in group]
    save("payments.csv", [{"row": p.row, "pay_ref": p.ref, "result": p.status, "type": p.out["rail"], "ccy": p.out["ccy"],
                           "amount": p.out["amount"], "requested_date": p.out["requested"], "execution_date": p.out.get("execution", ""),
                           "value_date": p.out.get("value", ""), "codes": " ".join(p.errors + p.warnings)} for p in everyone])
    save("exceptions.csv", [{"row": p.row, "pay_ref": p.ref, "code": c, "level": MEANING[c]["level"], "meaning_en": MEANING[c]["meaning_en"],
                             "meaning_zh": MEANING[c]["meaning_zh"]} for p in everyone for c in p.errors + p.warnings])
    save("bank_answers.csv", answers)
    matched = match(checked, answers, mt940)
    save("matching.csv", matched)
    for source, group in checked.items():
        print(f"File {source}: {len(group)} payments, {sum(p.status == 'SENT' for p in group)} sent, {sum(p.status == 'HELD' for p in group)} held;"
              f" types {dict(Counter(p.out['rail'] for p in group if p.status == 'SENT'))}")
    print("Bank:", dict(Counter(a["status"] for a in answers)))
    print("Statement:", len(read_mt940(mt940)), "messages, all balanced; matching", dict(Counter(m["result"] for m in matched)))
    if (ROOT / "schemas" / f"{MESSAGES['pain.001']}.xsd").exists():
        found = {name: errors(kind, data) for name, kind, data in (
            *((f"pain001_{s}", "pain.001", d) for s, d in xml.items()), *((f"pain002_{s}", "pain.002", d) for s, d in zip(xml, reports)),
            ("camt053", "camt.053", statement))}
        print("Schema errors:", {k: len(v) for k, v in found.items()})
    else:
        print("Schemas are not here: run 'python -m pfc schemas' to check the XML against them")


def uat():
    from .uat import run
    results = run()
    for r in results:
        print(r["id"], r["result"], r["requirement"], r["title"])
    failed = sum(r["result"] == "Fail" for r in results)
    print(f"{len(results) - failed} of {len(results)} passed")
    sys.exit(1 if failed else 0)


def schemas():
    """The schemas belong to ISO 20022, so they are downloaded and not kept in this repository."""
    for path, digest in SCHEMAS.items():
        with urllib.request.urlopen(SCHEMA_SOURCE + path, timeout=60) as r:
            data = r.read()
        name = path.rsplit("/", 1)[1]
        if hashlib.sha256(data).hexdigest() != digest:
            sys.exit(f"{name}: the file is not the one this project was tested with")
        (ROOT / "schemas").mkdir(exist_ok=True)
        (ROOT / "schemas" / name).write_bytes(data)
        print("saved", name)


def samples():
    from .samples import make
    make()


def book():
    from .book import write_all
    write_all()


if __name__ == "__main__":
    command = {f.__name__: f for f in (demo, uat, schemas, samples, book)}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    command() if command else print(__doc__)
