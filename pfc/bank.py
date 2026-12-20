"""A simulated bank: reads our pain.001 and answers with pain.002 (status) and camt.053 (statement).

It works from the XML only, so it also tests that the file contains what a bank needs.
"""
from datetime import datetime, timedelta
from decimal import Decimal

from .xml import document, load, put, write

OPENING = {"0010001001": Decimal("5000000.00"), "0010002002": Decimal("900000.00"),
           "0010003003": Decimal("3000000.00"), "0010004004": Decimal("60000000")}
FEE = {"SGD": Decimal("30.00"), "USD": Decimal("25.00"), "CNY": Decimal("150.00"), "JPY": Decimal("3000")}
BAD_ENDINGS = {"9901": "AC01", "9904": "AC04"}  # planted: account numbers with these endings are refused


def status_report(original, results, created):
    """results: list of (PmtInfId, InstrId, EndToEndId, TxSts, reason code)."""
    root = document("pain.002")
    top = put(root, "CstmrPmtStsRpt")
    put(top, "GrpHdr/MsgId", f"EXMP{created:%Y%m%d%H%M%S}")
    put(top, "GrpHdr/CreDtTm", created.isoformat(timespec="seconds"))
    refused = sum(r[3] == "RJCT" for r in results)
    put(top, "OrgnlGrpInfAndSts/OrgnlMsgId", original)
    put(top, "OrgnlGrpInfAndSts/OrgnlMsgNmId", "pain.001.001.09")
    put(top, "OrgnlGrpInfAndSts/GrpSts", "RJCT" if refused == len(results) else "PART" if refused else "ACSP")
    block = None
    for pmt, instr, e2e, status, reason in results:
        if block is None or block[0].text != pmt:
            block = put(top, "OrgnlPmtInfAndSts")
            put(block, "OrgnlPmtInfId", pmt)
        tx = put(block, "TxInfAndSts")
        put(tx, "OrgnlInstrId", instr)
        put(tx, "OrgnlEndToEndId", e2e)
        put(tx, "TxSts", status)
        if reason:
            put(tx, "StsRsnInf/Rsn/Cd", reason)
    return write(root)


def statements(items, created):
    """camt.053 from plain dictionaries: one per account and day."""
    root = document("camt.053")
    top = put(root, "BkToCstmrStmt")
    put(top, "GrpHdr/MsgId", f"EXMP{created:%Y%m%d%H%M%S}S")
    put(top, "GrpHdr/CreDtTm", created.isoformat(timespec="seconds"))
    for st in items:
        s = put(top, "Stmt")
        put(s, "Id", st["id"])
        put(s, "ElctrncSeqNb", st["number"])
        put(s, "CreDtTm", created.isoformat(timespec="seconds"))
        put(s, "Acct/Id/Othr/Id", st["account"])
        put(s, "Acct/Ccy", st["ccy"])
        for kind in ("OPBD", "CLBD", "CLAV"):
            if kind not in st:
                continue
            b = put(s, "Bal")
            put(b, "Tp/CdOrPrtry/Cd", kind)
            put(b, "Amt", abs(st[kind]), Ccy=st["ccy"])
            put(b, "CdtDbtInd", "DBIT" if st[kind] < 0 else "CRDT")
            put(b, "Dt/Dt", st["date"])
        for e in st["entries"]:
            n = put(s, "Ntry")
            put(n, "Amt", e["amount"], Ccy=st["ccy"])
            put(n, "CdtDbtInd", e["mark"])
            if e.get("reversal"):
                put(n, "RvslInd", "true")
            put(n, "Sts/Cd", "BOOK")
            put(n, "BookgDt/Dt", st["date"])
            put(n, "ValDt/Dt", e.get("value", st["date"]))
            put(n, "AcctSvcrRef", e["bank_ref"])
            put(n, "BkTxCd/Domn/Cd", "PMNT")
            put(n, "BkTxCd/Domn/Fmly/Cd", "ICDT" if e["mark"] == "DBIT" else "RCDT")
            put(n, "BkTxCd/Domn/Fmly/SubFmlyCd", e.get("type", "ESCT"))
            if e.get("e2e"):
                put(n, "NtryDtls/TxDtls/Refs/EndToEndId", e["e2e"])
            if e.get("name"):
                put(n, f"NtryDtls/TxDtls/RltdPties/{'Cdtr' if e['mark'] == 'DBIT' else 'Dbtr'}/Pty/Nm", e["name"])
            if e.get("text"):
                put(n, "NtryDtls/TxDtls/RmtInf/Ustrd", e["text"])
    return write(root)


def process(files):
    """Take our pain.001 files; return ([pain.002, ...], camt.053)."""
    balance, booked, reports, seq = dict(OPENING), {}, [], 0
    for data in files:
        x = load(data)
        created = datetime.fromisoformat(x.findtext(".//GrpHdr/CreDtTm")) + timedelta(minutes=20)
        results = []
        for block in x.iter("PmtInf"):
            account, day = block.findtext("DbtrAcct/Id/Othr/Id"), block.findtext("ReqdExctnDt/Dt")
            for t in block.iter("CdtTrfTxInf"):
                amount = Decimal(t.findtext("Amt/InstdAmt"))
                reason = BAD_ENDINGS.get(t.findtext("CdtrAcct/Id/Othr/Id")[-4:], "")
                if not reason and balance[account] < amount:
                    reason = "AM04"
                e2e = t.findtext("PmtId/EndToEndId")
                results.append((block.findtext("PmtInfId"), t.findtext("PmtId/InstrId"), e2e,
                                "RJCT" if reason else "ACSP", reason))
                if reason:
                    continue
                balance[account] -= amount
                seq += 1
                booked.setdefault((account, day), []).append(
                    {"amount": amount, "mark": "DBIT", "bank_ref": f"BK{seq:010d}", "e2e": e2e,
                     "name": t.findtext("Cdtr/Nm"), "text": t.findtext("RmtInf/Ustrd") or "", "fee": t.find("PmtId/UETR") is not None})
        reports.append(status_report(x.findtext(".//GrpHdr/MsgId"), results, created))

    items, running, number = [], dict(OPENING), {}
    ccy_of = {"0010001001": "SGD", "0010002002": "USD", "0010003003": "CNY", "0010004004": "JPY"}
    for (account, day), entries in sorted(booked.items()):
        ccy, fees = ccy_of[account], sum(e.pop("fee") for e in entries)
        if fees:
            seq += 1
            entries.append({"amount": FEE[ccy] * fees, "mark": "DBIT", "bank_ref": f"BK{seq:010d}", "type": "CHRG",
                            "text": f"TRANSFER CHARGES {fees} PAYMENTS"})
        if not number.get(account):  # one customer receipt on the first day of each account
            seq += 1
            entries.append({"amount": FEE[ccy] * 1000, "mark": "CRDT", "bank_ref": f"BK{seq:010d}", "e2e": "CUST7781",
                            "name": "NORTHWIND MARINE PTE LTD", "text": "SALES INVOICE 7781"})
        number[account] = number.get(account, 0) + 1
        opening = running[account]
        closing = opening + sum(e["amount"] if e["mark"] == "CRDT" else -e["amount"] for e in entries)
        running[account] = closing
        items.append({"id": f"ST{day.replace('-', '')}{account[-4:]}", "number": number[account], "account": account,
                      "ccy": ccy, "date": day, "OPBD": opening, "CLBD": closing, "CLAV": closing, "entries": entries})
    return reports, statements(items, created + timedelta(days=1))
