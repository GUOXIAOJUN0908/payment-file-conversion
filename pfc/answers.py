"""The bank's answers: pain.002 to a list for users, camt.053 to MT940 for the ERP. Rules S.. and D.. in spec/."""
import re
from datetime import date
from decimal import Decimal

from . import table
from .xml import load

REASONS = {r["code"]: r for r in table("bank_reasons")}
STATUS = {"ACSP": "Accepted", "ACCP": "Accepted", "ACSC": "Accepted", "PDNG": "Pending", "RJCT": "Rejected"}


def status_list(data):
    x = load(data)
    rows = []
    for tx in x.iter("TxInfAndSts"):
        code = tx.findtext("StsRsnInf/Rsn/Cd") or ""
        known = REASONS.get(code) or ({"meaning_en": f"Code {code}", "meaning_zh": f"代码 {code}",
                                       "next_step_en": "Ask the bank", "next_step_zh": "请联系银行"} if code else {})
        rows.append({"message_id": x.findtext(".//OrgnlGrpInfAndSts/OrgnlMsgId"), "pay_ref": tx.findtext("OrgnlEndToEndId"),
                     "status": STATUS.get(tx.findtext("TxSts"), "Unknown"), "reason_code": code,
                     **{k: known.get(k, "") for k in ("meaning_en", "meaning_zh", "next_step_en", "next_step_zh")}})
    return rows


def _amount(text):
    """D07: decimal comma, always present."""
    whole, _, cents = text.partition(".")
    return f"{whole},{cents}"


def _balance(stmt, kind):
    for b in stmt.iter("Bal"):
        if b.findtext("Tp/CdOrPrtry/Cd") == kind:
            mark = "D" if b.findtext("CdtDbtInd") == "DBIT" else "C"
            day = date.fromisoformat(b.findtext("Dt/Dt"))
            return f"{mark}{day:%y%m%d}{b.find('Amt').get('Ccy')}{_amount(b.findtext('Amt'))}"


def _wrap(text, width=65, lines=6):
    """Field 86. A line after the first must not start with ':' or '-', or a reader takes it for a new field."""
    out = []
    while text and len(out) < lines:
        cut = min(width, len(text))
        while cut < len(text) and text[cut] in ":-" and cut > 1:
            cut -= 1
        out.append(text[:cut])
        text = text[cut:]
    return "\n".join(out)


def to_mt940(data):
    messages = []
    for s in load(data).iter("Stmt"):
        m = [f":20:{s.findtext('Id')[-16:]}", f":25:{s.findtext('Acct/Id/Othr/Id')}",  # D01, D02
             f":28C:{int(s.findtext('ElctrncSeqNb')):05d}/001", f":60F:{_balance(s, 'OPBD')}"]  # D03, D04
        for e in s.iter("Ntry"):
            value, booked = (date.fromisoformat(e.findtext(f"{t}/Dt")) for t in ("ValDt", "BookgDt"))
            mark = {"DBIT": "D", "CRDT": "C"}[e.findtext("CdtDbtInd")]
            if e.findtext("RvslInd") == "true":  # a reversed debit arrives as a credit, and the other way round
                mark = {"C": "RD", "D": "RC"}[mark]
            kind = "NCHG" if e.findtext("BkTxCd/Domn/Fmly/SubFmlyCd") == "CHRG" else "NTRF"
            full = e.findtext("NtryDtls/TxDtls/Refs/EndToEndId") or ""
            short = full if 0 < len(full) <= 16 else "NONREF"  # D09
            m.append(f":61:{value:%y%m%d}{booked:%m%d}{mark}{_amount(e.findtext('Amt'))}{kind}{short}//{e.findtext('AcctSvcrRef')[:16]}")
            party = e.findtext("NtryDtls/TxDtls/RltdPties/Cdtr/Pty/Nm") or e.findtext("NtryDtls/TxDtls/RltdPties/Dbtr/Pty/Nm")
            parts = [("EREF", full), ("NAME", party), ("REMI", e.findtext("NtryDtls/TxDtls/RmtInf/Ustrd"))]
            m.append(":86:" + _wrap("".join(f"/{k}/{v}" for k, v in parts if v)))  # D11 to D13
        m.append(f":62F:{_balance(s, 'CLBD')}")
        if _balance(s, "CLAV"):
            m.append(f":64:{_balance(s, 'CLAV')}")
        messages.append("\n".join(m) + "\n-")
    return "\n".join(messages) + "\n"


LINE = re.compile(r"(\d{6})(\d{4})(R?[CD])(\d+,\d*)N(\w{3})(.{1,16}?)//(.{1,16})")


def read_mt940(text):
    """Read the MT940 back as an ERP would, and check every message: opening + entries = closing."""
    result = []
    for block in text.strip().split("\n-"):
        if not block.strip():
            continue
        fields = [(t, v.replace("\n", "")) for t, v in re.findall(r"^:(\w+):(.*(?:\n(?!:\w+:).*)*)", block, re.M)]
        money = lambda v: Decimal(v[10:].replace(",", ".").rstrip(".")) * (-1 if v[0] == "D" else 1)
        one = dict(f for f in fields if f[0] not in ("61", "86"))
        entries = []
        for tag, v in fields:
            if tag == "61":
                g = LINE.fullmatch(v).groups()
                sign = 1 if g[2] in ("C", "RD") else -1
                entries.append({"amount": sign * Decimal(g[3].replace(",", ".").rstrip(".")), "type": g[4], "ref16": g[5], "bank_ref": g[6]})
            elif tag == "86":
                found = re.match(r"/EREF/([^/]*)", v)
                entries[-1]["eref"], entries[-1]["text"] = (found.group(1) if found else ""), v
        opening, closing = money(one["60F"]), money(one["62F"])
        if opening + sum(e["amount"] for e in entries) != closing:
            raise ValueError(f"message {one['20']} does not balance")
        result.append({"account": one["25"], "opening": opening, "closing": closing, "entries": entries})
    return result
