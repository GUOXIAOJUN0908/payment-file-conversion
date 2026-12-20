"""Write the specification for readers: one Excel workbook and one Markdown page, from the same CSV files the program uses."""
import json
import re

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from . import PROFILE, ROOT, table
from .uat import run

STATUS = {"M": "Mandatory", "C": "Conditional", "O": "Optional"}
NAVY, PALE, LINE = "1F3A5F", "F3F6FA", Side(style="thin", color="D5DBE3")
A_MAP = [("id", "Row", 6), ("source_field_a", "ERP field", 22), ("source_field_b", "Shanghai template field", 22),
         ("target_path", "Target path in pain.001", 46), ("status", "Status", 12), ("format", "Format", 20), ("rule", "Rule", 52),
         ("example_a", "Example, ERP", 20), ("example_b", "Example, Shanghai", 22), ("example_target", "Example, result", 26),
         ("codes", "Error codes", 12), ("requirement", "Requirement", 13)]


def readable(value):
    """The change in a test case or its expected result, as text for a person."""
    data = json.loads(value)
    if not data:
        return "Standard payment, no change"
    show = lambda v: "(empty)" if v == "" else ", ".join(map(str, v)) if isinstance(v, list) and v else "none" if v == [] else str(v)
    parts = []
    for k, v in data.items():
        if k == "xml":
            parts += [f"{p} = {x}" for p, x in v.items()]
        elif k == "codes" and v and isinstance(v[0], list):
            parts.append("codes per payment: " + " | ".join(show(x) for x in v))
        elif isinstance(v, dict):
            parts.append(f"{k}: " + "; ".join(f"{a} = {show(b)}" for a, b in v.items()))
        else:
            parts.append(f"{k} = {show(v)}" if k != "absent" else f"not in the message: {show(v)}")
    return "\n".join(parts)


def trace(results):
    """For every requirement: mapping rows and test cases. None may be empty unless it is out of scope."""
    maps = [r for name in ("map_pain001", "map_status", "map_mt940") for r in table(name)]
    rows = []
    for r in table("requirements"):
        cases = [c for c in results if c["requirement"] == r["id"]]
        rows.append({"id": r["id"], "requirement": r["requirement"], "mapping": ", ".join(m["id"] for m in maps if r["id"] in m["requirement"].split(", ")),
                     "cases": ", ".join(c["id"] for c in cases), "n": len(cases)})
    return rows


def sheet(book, title, note, head, rows):
    ws = book.create_sheet(title)
    ws["A1"], ws["A2"] = title, note
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14, color=NAVY), Font(italic=True, color="5B6673")
    for c, (_, name, width) in enumerate(head, 1):
        cell = ws.cell(4, c, name)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = width
    for n, row in enumerate(rows, 5):
        for c, (key, _, _) in enumerate(head, 1):
            value = row[key]
            cell = ws.cell(n, c, value)
            if isinstance(value, str) and not value.startswith("=COUNT"):
                cell.data_type = "s"  # never a formula, and account numbers keep their zeros
            cell.alignment, cell.border = Alignment(wrap_text=True, vertical="top"), Border(bottom=LINE)
            if n % 2:
                cell.fill = PatternFill("solid", fgColor=PALE)
    ws.freeze_panes = "B5"
    ws.auto_filter.ref = f"A4:{get_column_letter(len(head))}{4 + len(rows)}"
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    return ws


def write_all():
    results = run()
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    book = Workbook()
    front = book.active
    front.title = "Read me"
    for row in [("Payment file conversion: mapping specification",), ("Personal project with invented data. Not a bank's document.",), (),
                ("Sheet", "What it answers"), ("Requirements", "What the business asked for, and how we know it is done"),
                ("CSV to pain.001", "Where every field of the payment message comes from, for both source files"),
                ("pain.002 to list", "How the bank's answer becomes a list that users can act on"),
                ("camt.053 to MT940", "How the new bank statement becomes the old format that the ERP reads"),
                ("Code lists", "How codes and Chinese values are translated"), ("Value dates", "Rules for holidays, cut-off times and lead days"),
                ("Cut-off times", "Times and lead days for every payment type"), ("Holidays", "Days on which a currency cannot be paid"),
                ("Character rules", "How text is cleaned"), ("Error codes", "What users see, in English and Chinese"),
                ("Bank reasons", "The bank's reason codes and the next step"), ("UAT cases", "Test cases with expected and actual results"),
                ("Traceability", "Every requirement with its mapping rows and test cases")]:
        front.append(row)
    front["A1"].font, front["A2"].font = Font(bold=True, size=16, color=NAVY), Font(italic=True, color="5B6673")
    front.column_dimensions["A"].width, front.column_dimensions["B"].width = 26, 80
    for c in front[4]:
        c.font = Font(bold=True)

    sheet(book, "Requirements", "Priority: Must, Should, or Won't (phase 2)",
          [("id", "Id", 7), ("priority", "Priority", 14), ("requirement", "Requirement", 60), ("acceptance", "Accepted when", 80)], table("requirements"))
    maps = [{**r, "status": STATUS[r["status"]], "target_path": re.sub("^CstmrCdtTrfInitn/", "", r["target_path"])} for r in table("map_pain001")]
    sheet(book, "CSV to pain.001", "Message pain.001.001.09. All paths are below Document/CstmrCdtTrfInitn", A_MAP, maps)
    sheet(book, "pain.002 to list", "Message pain.002.001.10. All paths are below Document/CstmrPmtStsRpt",
          [("id", "Row", 6), ("source_path", "Source path", 52), ("target_column", "Column in the list", 28), ("rule", "Rule", 60),
           ("example_target", "Example, result", 34), ("requirement", "Requirement", 13)], table("map_status"))
    sheet(book, "camt.053 to MT940", "Message camt.053.001.08. All paths are below Document/BkToCstmrStmt",
          [("id", "Row", 6), ("source_path", "Source path", 46), ("target_field", "MT940 field", 18), ("format", "Format", 16), ("rule", "Rule", 64),
           ("example_target", "Example, result", 36), ("requirement", "Requirement", 13)], table("map_mt940"))
    sheet(book, "Code lists", "The purpose codes for China are only used for CNY payments to China",
          [("list", "List", 12), ("source_a", "ERP value", 18), ("source_b", "Shanghai value", 18), ("target", "Code sent", 14), ("meaning", "Meaning", 46)], table("code_lists"))
    sheet(book, "Value dates", "How the execution date is found", [("id", "Rule", 7), ("rule", "Rule", 90), ("example", "Example", 60)], table("value_dates"))
    rails = [{"type": k, "cutoff": v["cutoff"] or "none, runs all day", "lead": v["lead_days"]} for k, v in PROFILE["rails"].items()]
    sheet(book, "Cut-off times", "Singapore time. Times and lead days are invented for this project",
          [("type", "Payment type", 16), ("cutoff", "Cut-off", 22), ("lead", "Lead days", 12)], rails)
    sheet(book, "Holidays", "Loaded up to 31 March 2027. Sources are in the README",
          [("calendar", "Calendar", 12), ("date", "Date", 14), ("name", "Holiday", 40)], table("holidays", "config"))
    sheet(book, "Character rules", "Used for names, addresses and remittance text",
          [("id", "Rule", 7), ("rule", "Rule", 90), ("example_in", "Source", 28), ("example_out", "Result", 28)], table("character_rules"))
    sheet(book, "Error codes", "Hold: this payment is not sent. Stop file: nothing is sent. Warning: sent, please check",
          [("code", "Code", 8), ("level", "Level", 12), ("meaning_en", "Meaning", 64), ("meaning_zh", "说明", 48)], table("error_codes"))
    sheet(book, "Bank reasons", "Reason codes in pain.002",
          [("code", "Code", 8), ("meaning_en", "Meaning", 46), ("meaning_zh", "说明", 30), ("next_step_en", "Next step", 60), ("next_step_zh", "下一步", 48)], table("bank_reasons"))
    cases = [{**r, "source": {"A": "ERP", "B": "Shanghai"}.get(r["source"], ""), "given": readable(r["given"]), "expected": readable(r["expected"]),
              "got": readable(r["got"])} for r in results]
    ws = sheet(book, "UAT cases", "'Given' is the change from a standard payment. Expected results were written by hand",
               [("id", "Case", 7), ("requirement", "Requirement", 13), ("title", "Title", 44), ("source", "File", 10), ("given", "Given", 44),
                ("submitted", "Submitted", 20), ("expected", "Expected", 60), ("got", "Actual", 60), ("result", "Result", 9)], cases)
    ws.conditional_formatting.add(f"I5:I{4 + len(cases)}", CellIsRule(operator="equal", formula=['"Pass"'], font=Font(color="1E7B34", bold=True)))
    ws.conditional_formatting.add(f"I5:I{4 + len(cases)}", CellIsRule(operator="equal", formula=['"Fail"'], font=Font(color="B3261E", bold=True)))
    last = 4 + len(cases)
    rows = [{**t, "n": f"=COUNTIF('UAT cases'!$B$5:$B${last},A{n})", "passed": f"=COUNTIFS('UAT cases'!$B$5:$B${last},A{n},'UAT cases'!$I$5:$I${last},\"Pass\")"}
            for n, t in enumerate(trace(results), 5)]
    sheet(book, "Traceability", "Requirements without a test case here are covered by the automatic tests in tests/",
          [("id", "Requirement", 13), ("requirement", "Text", 64), ("mapping", "Mapping rows", 44), ("cases", "Test cases", 44), ("n", "Cases", 8), ("passed", "Passed", 8)], rows)
    book.save(docs / "mapping_specification.xlsx")

    def md(head, rows):
        cell = lambda v: str(v).replace("|", "\\|").replace("\n", "<br>").replace("<Id", "&lt;Id")
        return "\n".join(["| " + " | ".join(n for _, n, *_ in head) + " |", "|" + "---|" * len(head),
                          *("| " + " | ".join(cell(r[k]) for k, *_ in head) + " |" for r in rows)]) + "\n"
    page = ["# Mapping specification\n", "The same content is in [mapping_specification.xlsx](mapping_specification.xlsx), with code lists, calendars and test cases.",
            "Both are made from the files in `spec/`, which the program also reads. Do not edit them by hand.\n",
            "## A. Source files to pain.001.001.09\n", "Paths are below `Document/CstmrCdtTrfInitn`.\n",
            md([(k, n) for k, n, _ in A_MAP if k not in ("example_a", "example_b", "format")], maps),
            "## B. pain.002.001.10 to the list for users\n", "Paths are below `Document/CstmrPmtStsRpt`.\n",
            md([("id", "Row"), ("source_path", "Source path"), ("target_column", "Column"), ("rule", "Rule"), ("example_target", "Example")], table("map_status")),
            "## C. camt.053.001.08 to MT940\n", "Paths are below `Document/BkToCstmrStmt`.\n",
            md([("id", "Row"), ("source_path", "Source path"), ("target_field", "Field"), ("format", "Format"), ("rule", "Rule"), ("example_target", "Example")], table("map_mt940")),
            "## D. Value dates\n", md([("id", "Rule"), ("rule", "Text"), ("example", "Example")], table("value_dates")),
            "## E. Error codes\n", md([("code", "Code"), ("level", "Level"), ("meaning_en", "Meaning"), ("meaning_zh", "说明")], table("error_codes"))]
    (docs / "mapping_specification.md").write_text("\n".join(page), encoding="utf-8")
    passed = sum(r["result"] == "Pass" for r in results)
    (docs / "uat_report.md").write_text(
        f"# UAT report\n\n{passed} of {len(results)} cases passed. Expected results were written by hand; `python -m pfc uat` runs them again.\n\n"
        + md([("id", "Case"), ("requirement", "Req."), ("title", "Title"), ("given", "Given"), ("expected", "Expected"), ("result", "Result")], cases), encoding="utf-8")
    print(f"docs/: workbook with {len(book.sheetnames)} sheets, mapping page, UAT report ({passed} of {len(results)} passed)")
