"""Write the accepted payments as pain.001.001.09. Rule numbers (M..) are rows of spec/map_pain001.csv."""
import hashlib
from itertools import groupby

from . import PROFILE
from .xml import document, put, write


def uetr(*parts):
    """A version 4 UUID that is the same when the same file is converted again."""
    h = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-{'89ab'[int(h[16], 16) % 4]}{h[17:20]}-{h[20:32]}"


def block_key(p):
    return p.out["debit"], p.out["rail"], p.out["block_purpose"], p.out["execution"]


def message_id(source, submitted):
    return f"{PROFILE['customer']['id']}{submitted:%Y%m%d%H%M}{source}"


def build(payments, source, submitted):
    sent = sorted((p for p in payments if p.status == "SENT"), key=lambda p: (*block_key(p), p.row))
    if not sent:
        return None
    customer, msg = PROFILE["customer"], message_id(source, submitted)
    root = document("pain.001")
    top = put(root, "CstmrCdtTrfInitn")
    head = put(top, "GrpHdr")
    put(head, "MsgId", msg)  # M01
    put(head, "CreDtTm", submitted.isoformat(timespec="seconds"))  # M02
    put(head, "NbOfTxs", len(sent))  # M03
    put(head, "CtrlSum", sum(p.out["amount"] for p in sent))  # M04
    put(head, "InitgPty/Nm", customer["name"])  # M05
    put(head, "InitgPty/Id/OrgId/Othr/Id", customer["id"])  # M06

    for n, ((debit, rail, purpose, execution), group) in enumerate(groupby(sent, key=block_key), 1):
        group = list(group)
        b = put(top, "PmtInf")
        put(b, "PmtInfId", f"{msg}-{n:03d}")  # M07
        put(b, "PmtMtd", "TRF")  # M08
        put(b, "BtchBookg", "false")  # M09
        put(b, "NbOfTxs", len(group))  # M10
        put(b, "CtrlSum", sum(p.out["amount"] for p in group))  # M11
        if rail == "RTGS":
            put(b, "PmtTpInf/InstrPrty", "HIGH")  # M12
        if rail in ("FAST", "RTGS"):
            put(b, "PmtTpInf/SvcLvl/Cd", {"FAST": "URNS", "RTGS": "URGP"}[rail])  # M13
        if purpose == "SALA":
            put(b, "PmtTpInf/CtgyPurp/Cd", "SALA")  # M14
        elif purpose:
            put(b, "PmtTpInf/CtgyPurp/Prtry", purpose)  # M15
        put(b, "ReqdExctnDt/Dt", execution)  # M16
        put(b, "Dbtr/Nm", customer["name"])  # M17
        put(b, "DbtrAcct/Id/Othr/Id", debit)  # M18
        put(b, "DbtrAcct/Ccy", PROFILE["accounts"][debit])  # M19
        put(b, "DbtrAgt/FinInstnId/BICFI", PROFILE["bank_bic"])  # M20
        for p in group:
            o = p.out
            t = put(b, "CdtTrfTxInf")
            put(t, "PmtId/InstrId", p.row)  # M21
            put(t, "PmtId/EndToEndId", o["ref"])  # M22
            if rail == "TT":
                put(t, "PmtId/UETR", uetr(msg, o["ref"]))  # M23
            if o["purpose"]:
                put(t, "PmtTpInf/CtgyPurp/Prtry", o["purpose"])  # M24
            put(t, "Amt/InstdAmt", o["amount"], Ccy=o["ccy"])  # M25, M26
            if o["charges"]:
                put(t, "ChrgBr", o["charges"])  # M27
            put(t, "CdtrAgt/FinInstnId/BICFI", o["bic"])  # M28
            put(t, "Cdtr/Nm", o["name"])  # M29
            address = [("TwnNm", o["city"]), ("Ctry", o["ctry"]), *(("AdrLine", a) for a in o["addr"])]  # M30 to M32
            for tag, value in address:
                if value and o["city"] and o["ctry"]:
                    put(t, f"Cdtr/PstlAdr/{tag}", value)
            put(t, "CdtrAcct/Id/Othr/Id", o["acct"])  # M33
            if o["invoice"]:
                put(t, "RmtInf/Ustrd", o["invoice"])  # M34
    return write(root)
