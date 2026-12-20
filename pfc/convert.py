"""Read a source file, check every payment and decide how it is sent. Rule numbers (M..) are rows of spec/map_pain001.csv."""
import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

from . import PROFILE, table
from .dates import LOADED_TO, schedule

# field: (column in the ERP export, column in the Chinese template)
COLUMNS = {
    "ref": ("PayRef", "付款编号"), "date": ("ValueDate", "付款日期"), "debit": ("DebitAcct", "付款账号"),
    "ccy": ("Ccy", "币种"), "amount": ("Amount", "金额"), "name": ("BenefName", "收款人英文名称"),
    "acct": ("BenefAcct", "收款人账号"), "bic": ("BenefBankBIC", "收款银行BIC"), "addr": ("BenefAddr", "收款人地址"),
    "city": ("BenefCity", "城市"), "ctry": ("BenefCtry", "国家"), "charges": ("Charges", "费用承担"),
    "priority": ("Priority", "加急"), "purpose": ("Purpose", "付款用途"), "invoice": ("InvoiceRef", "发票号"),
}
NOT_SENT = {"A": set(), "B": {"收款人中文名称"}}
TRAILER = {"A": "TRAILER", "B": "合计"}
MANDATORY = ("ref", "date", "debit", "ccy", "amount", "name", "acct", "bic")
CODES = {}
for r in table("code_lists"):
    CODES.setdefault((r["list"], "A"), {})[r["source_a"]] = r["target"]
    CODES.setdefault((r["list"], "B"), {})[r["source_b"]] = r["target"]
CHINA_PURPOSE = {"CGODDR", "CSTRDR", "CCTFDR", "COCADR", "CCDNDR"}
NUMBER = r"(\d+|\d{1,3}(,\d{3})+)(\.\d+)?"
ALLOWED = re.compile(r"[^A-Za-z0-9/\-?:().,'+ ]")
LETTERS = str.maketrans({"ß": "ss", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ł": "l", "Ł": "L", "&": " and "})


class FileStopped(Exception):
    def __init__(self, code, detail):
        super().__init__(f"{code}: {detail}")
        self.code = code


@dataclass
class Payment:
    row: str
    ref: str
    raw: dict
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    out: dict = field(default_factory=dict)

    @property
    def status(self):
        return "HELD" if self.errors else "SENT"


def clean(text):
    """Text in the bank's character set (M29, M32, M34). Returns (text, changed)."""
    plain = " ".join(unicodedata.normalize("NFKC", text).split())
    new = unicodedata.normalize("NFKD", plain.translate(LETTERS))
    new = "".join(c for c in new if not unicodedata.combining(c))
    new = " ".join(ALLOWED.sub(" ", new).split())
    return new, new != plain


def parse_date(text):
    m = re.fullmatch(r"(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})日?", text)
    try:
        return date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


def parse_amount(text, ccy):
    """M25: plain or correctly grouped number, above zero, with the decimals the currency allows."""
    if not re.fullmatch(NUMBER, text):
        return None
    number = text.replace(",", "")
    if len(number.partition(".")[2]) > PROFILE["decimals"].get(ccy, 2) or Decimal(number) <= 0:
        return None
    return Decimal(number)


def read(text, source):
    """Split a source file into rows and check columns and trailer."""
    lines = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    lines = [x for x in lines if any(c.strip() for c in x)]
    side = "AB".index(source)
    want = {c[side] for c in COLUMNS.values()} | NOT_SENT[source]
    if not lines or set(lines[0]) != want:
        raise FileStopped("E15", "missing or unknown columns: " + ", ".join(sorted(want ^ set(lines[0] if lines else []))))
    width = len(lines[0])
    rows, last = [x + [""] * (width - len(x)) for x in lines[1:-1]], lines[-1] + ["", ""]
    i = lines[0].index(COLUMNS["amount"][side])
    total = Decimal(0)
    for n, r in enumerate(rows, 1):
        value = unicodedata.normalize("NFKC", r[i]).strip()
        if value and not re.fullmatch("-?" + NUMBER, value):  # the total cannot be checked
            raise FileStopped("E14", f"the amount in payment {n} is not a number: {value}")
        total += Decimal(value.replace(",", "") or 0)
    trailer = [unicodedata.normalize("NFKC", c).replace(",", "").strip() for c in last[:3]]
    stated = Decimal(trailer[2]) if re.fullmatch(r"-?\d+(\.\d+)?", trailer[2]) else None
    if last[0] != TRAILER[source] or trailer[1] != str(len(rows)) or stated != total:
        raise FileStopped("E14", f"trailer {last[:3]}, file has {len(rows)} payments and a total of {total}")
    return [dict(zip(lines[0], r)) for r in rows]


def check(raw, source, row, submitted: datetime, used):
    """One payment. `used` holds the references that may not be used again."""
    side = "AB".index(source)
    v = {k: " ".join(unicodedata.normalize("NFKC", raw.get(c[side], "")).split()) for k, c in COLUMNS.items()}
    p = Payment(row, v["ref"], raw)
    hold, warn, o = p.errors.append, p.warnings.append, p.out

    if any(not v[k] for k in MANDATORY):
        hold("E01")

    if v["ref"]:  # M22
        if not re.fullmatch(r"[A-Za-z0-9]{1,35}", v["ref"]):
            hold("E11")
        if v["ref"] in used:
            hold("E07")
        used.add(v["ref"])
    o["ref"] = v["ref"]

    o["ccy"] = CODES["currency", source].get(v["ccy"])  # M26
    if v["ccy"] and not o["ccy"]:
        hold("E03")
    o["amount"] = parse_amount(v["amount"], o["ccy"])  # M25
    if v["amount"] and o["amount"] is None:
        hold("E02")

    o["debit"] = v["debit"]  # M18, M19
    if v["debit"] and v["debit"] not in PROFILE["accounts"]:
        hold("E08")
    elif v["debit"] and o["ccy"] and PROFILE["accounts"][v["debit"]] != o["ccy"]:
        hold("E13")

    bic = v["bic"].upper()  # M28
    if bic and not re.fullmatch(r"[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?", bic):
        hold("E04")
        bic = ""
    o["bic"] = bic + "XXX" if len(bic) == 8 else bic

    o["name"], cleaned = clean(v["name"])  # M29
    if v["name"] and (re.search(r"[\u3400-\u9fff]", v["name"]) or not o["name"]):
        hold("E05")
        cleaned = False  # the name is not sent, so there is nothing to warn about
    o["name"] = o["name"][:140]
    o["city"], city_cleaned = clean(v["city"])  # M30
    o["city"] = o["city"][:35]
    o["ctry"] = CODES["country", source].get(v["ctry"], v["ctry"] if re.fullmatch("[A-Z]{2}", v["ctry"]) else "")  # M31
    addr, addr_cleaned = clean(v["addr"])  # M32
    o["addr"] = [a for a in (addr[:70], addr[70:140]) if a]
    o["acct"] = re.sub(r"[ -]", "", v["acct"])  # M33
    o["invoice"], inv_cleaned = clean(v["invoice"])  # M34
    if cleaned or city_cleaned or addr_cleaned or inv_cleaned or len(addr) > 140 or len(o["invoice"]) > 140:
        warn("W02")
    o["invoice"] = o["invoice"][:140]

    purpose = CODES["purpose", source].get(v["purpose"], "")
    urgent = CODES["priority", source].get(v["priority"]) == "URGENT"
    domestic = o["bic"][4:6] == "SG" and o["ccy"] == "SGD"
    if not domestic:
        rail = "TT"
    elif not urgent:
        rail = "GIRO"
    else:  # M12, M13
        rail = "FAST" if (o["amount"] or 0) <= Decimal(PROFILE["fast_limit"]) else "RTGS"
    o["rail"] = rail
    o["block_purpose"] = ("SALA" if purpose == "SALA" else "OTHR") if domestic else ""  # M14, M15

    if rail == "TT" and o["bic"]:
        if not o["city"] or not o["ctry"]:
            hold("E09")
    o["purpose"] = ""  # M24
    if o["ccy"] == "CNY" and "CN" in (o["ctry"], o["bic"][4:6]):
        if purpose in CHINA_PURPOSE:
            o["purpose"] = purpose
        else:
            hold("E06")
    if o["ctry"] and o["bic"] and o["ctry"] != o["bic"][4:6]:
        warn("W03")

    charges = CODES["charges", source].get(v["charges"], "")  # M27
    if v["charges"] and not charges:
        hold("E10")
    o["charges"] = (charges or "SHAR") if rail in ("TT", "RTGS") else ""

    day = parse_date(v["date"])  # M16
    if v["date"]:
        last = min(submitted.date() + timedelta(days=PROFILE["max_days_ahead"]), LOADED_TO)
        if day is None or not submitted.date() <= day <= last:
            hold("E12")
        elif o["ccy"]:
            o["execution"], o["value"] = schedule(day, submitted, rail, o["ccy"])
            if o["value"] != day:
                warn("W01")
    o["requested"] = day
    return p


def convert(text, source, submitted, sent_before=None):
    """Check a whole file. `sent_before` holds the references of earlier files and is extended with this one.

    A held payment never reached the bank, so its reference may be used again once the mistake is corrected.
    """
    sent_before = set() if sent_before is None else sent_before
    used = set(sent_before)
    payments = [check(raw, source, f"{source}-{i:05d}", submitted, used) for i, raw in enumerate(read(text, source), 1)]
    sent_before |= {p.ref for p in payments if p.status == "SENT"}
    return payments
