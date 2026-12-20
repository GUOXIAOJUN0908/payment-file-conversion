"""Checks on the whole round trip, and on the specification itself."""
import re
from datetime import date, datetime
from decimal import Decimal

import pytest

from pfc import ROOT, table
from pfc.__main__ import FILES, match, run_files
from pfc.answers import read_mt940, to_mt940
from pfc.bank import statements
from pfc.convert import COLUMNS, NOT_SENT, convert
from pfc.dates import good
from pfc.pain001 import build
from pfc.samples import PLANTED_A, PLANTED_B
from pfc.uat import run
from pfc.xml import errors, leaf_paths, load

needs_schemas = pytest.mark.skipif(not (ROOT / "schemas/pain.001.001.09.xsd").exists(), reason="run 'python -m pfc schemas' first")


@pytest.fixture(scope="module")
def trip():
    return run_files()


@pytest.mark.parametrize("case", run(), ids=lambda c: c["id"])
def test_uat_case(case):
    assert case["result"] == "Pass", f"{case['title']}: expected {case['expected']}, got {case['got']}"


def test_only_planted_mistakes_are_found(trip):
    for source, planted in (("A", PLANTED_A), ("B", PLANTED_B)):
        for n, p in enumerate(trip[0][source], 1):
            assert set(p.errors + p.warnings) == planted.get(n, ({}, set()))[1], p.row


def test_totals_in_the_message(trip):
    for source, data in trip[1].items():
        x = load(data)
        sent = [p for p in trip[0][source] if p.status == "SENT"]
        amounts = [Decimal(a.text) for a in x.iter("InstdAmt")]
        assert int(x.findtext(".//GrpHdr/NbOfTxs")) == len(amounts) == len(sent)
        assert Decimal(x.findtext(".//GrpHdr/CtrlSum")) == sum(amounts) == sum(p.out["amount"] for p in sent)
        for b in x.iter("PmtInf"):
            assert Decimal(b.findtext("CtrlSum")) == sum(Decimal(a.text) for a in b.iter("InstdAmt"))


def test_execution_dates_are_good_days(trip):
    for p in (p for group in trip[0].values() for p in group if p.status == "SENT" and p.out["rail"] != "FAST"):
        assert good(p.out["execution"], p.out["ccy"]) and good(p.out["value"], p.out["ccy"])


def test_every_payment_is_on_the_statement_once(trip):
    rows = match(trip[0], trip[3], trip[5])
    assert len(rows) == 40 and {r["result"] for r in rows} == {"OK"}
    assert sum(r["bank_status"] == "Rejected" for r in rows) == 3


def test_matching_finds_a_missing_and_a_wrong_entry(trip):
    ref = next(a["pay_ref"] for a in trip[3] if a["status"] == "Accepted")
    broken = trip[5].replace(f"/EREF/{ref}", "/EREF/SOMETHINGELSE")
    assert [r["pay_ref"] for r in match(trip[0], trip[3], broken) if r["result"] == "CHECK"] == [ref]


def test_unbalanced_statement_is_refused(trip):
    with pytest.raises(ValueError, match="does not balance"):
        read_mt940(trip[5].replace(":62F:C", ":62F:D", 1))


def test_mt940_lines_fit(trip):
    for line in trip[5].splitlines():
        assert len(line) <= 69  # four characters of tag and 65 of text
        if line.startswith(":61:"):
            reference, bank_reference = re.split("NTRF|NCHG", line)[1].split("//")
            assert 0 < len(reference) <= 16 and 0 < len(bank_reference) <= 16


def test_long_text_never_starts_a_line_like_a_field():
    text = "X" * 34 + ":62F:C261230SGD1,00"  # the colon would be the first character of the second line
    entry = {"amount": Decimal(5), "mark": "DBIT", "bank_ref": "BK1", "e2e": "R" * 20, "text": text}
    st = {"id": "ST1", "number": 1, "account": "0010001001", "ccy": "SGD", "date": "2026-12-30", "OPBD": Decimal(10), "CLBD": Decimal(5), "entries": [entry]}
    mt940 = to_mt940(statements([st], datetime(2026, 12, 30, 10)))
    assert read_mt940(mt940)[0]["closing"] == 5
    assert sum(line.startswith(":62F:") for line in mt940.splitlines()) == 1


@needs_schemas
def test_messages_follow_the_schemas(trip):
    for data in trip[1].values():
        assert errors("pain.001", data) == []
    for data in trip[2]:
        assert errors("pain.002", data) == []
    assert errors("camt.053", trip[4]) == []


@needs_schemas
def test_schema_check_finds_a_mistake(trip):
    assert errors("pain.001", trip[1]["A"].replace(b"<PmtMtd>TRF</PmtMtd>", b"<PmtMtd>XXX</PmtMtd>", 1))


def test_every_element_is_in_the_mapping_and_the_other_way_round(trip):
    mapped = {r["target_path"] for r in table("map_pain001")}
    used = set().union(*(leaf_paths(load(data)) for data in trip[1].values()))
    assert used == mapped


def test_mapping_names_the_columns_the_program_reads():
    for side, source, key in ((0, "A", "source_field_a"), (1, "B", "source_field_b")):
        named = {f for r in table("map_pain001") for f in r[key].split(", ") if f and not f.startswith("(")}
        assert named == {c[side] for c in COLUMNS.values()}
        assert not named & NOT_SENT[source]


def test_codes_and_requirements_exist():
    codes, reqs = {r["code"] for r in table("error_codes")}, {r["id"] for r in table("requirements")}
    mapping = [r for n in ("map_pain001", "map_status", "map_mt940") for r in table(n)]
    for r in mapping:
        assert set(r["requirement"].split(", ")) <= reqs, r["id"]
        assert set(filter(None, r.get("codes", "").split(", "))) <= codes, r["id"]
    tested = {c for r in table("uat_cases") for c in codes if c in r["expected"]}
    assert tested == codes, f"no test case for {codes - tested}"


def test_same_file_gives_the_same_message():
    source, path, submitted = FILES[0]
    text = (ROOT / path).read_text(encoding="utf-8-sig")
    assert build(convert(text, source, submitted), source, submitted) == build(convert(text, source, submitted), source, submitted)


def test_same_file_twice_sends_nothing_the_second_time():
    source, path, submitted = FILES[0]
    text, sent_before = (ROOT / path).read_text(encoding="utf-8-sig"), set()
    first, second = convert(text, source, submitted, sent_before), convert(text, source, submitted, sent_before)
    again = [p.ref for p in second if p.status == "SENT"]
    assert sum(p.status == "SENT" for p in first) == 29 and again == []


def test_calendar_end_is_an_error_not_a_guess():
    with pytest.raises(ValueError):
        good(date(2027, 4, 1), "SGD")
