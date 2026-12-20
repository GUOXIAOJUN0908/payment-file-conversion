"""Make the two sample files. Names, accounts and banks are invented; mistakes are planted on purpose and listed below."""
import csv
import random
from decimal import Decimal

from . import ROOT

A_HEAD = ["PayRef", "ValueDate", "DebitAcct", "Ccy", "Amount", "BenefName", "BenefAcct", "BenefBankBIC", "BenefAddr",
          "BenefCity", "BenefCtry", "Charges", "Priority", "Purpose", "InvoiceRef"]
B_HEAD = ["付款编号", "付款日期", "付款账号", "币种", "金额", "收款人中文名称", "收款人英文名称", "收款人账号", "收款银行BIC",
          "收款人地址", "城市", "国家", "费用承担", "加急", "付款用途", "发票号"]
SG = [("Lion Bay Packaging Pte Ltd", "10 Harbour Road"), ("Keppel Crest Logistics Pte Ltd", "8 Tuas Avenue 3"),
      ("Merlion Tools Pte Ltd", "21 Ubi Road 1"), ("Straits Testing Lab Pte Ltd", "5 Science Park Drive"),
      ("Orchid Office Supplies Pte Ltd", "33 Bendemeer Road"), ("Raffles Cleaning Services Pte Ltd", "2 Kallang Way")]
US = [("Lakeshore Bearings Inc", "400 W Adams Street", "Chicago"), ("Bayview Sensors LLC", "55 Harrison Street", "Oakland")]
JP = [("Kitahama Seimitsu KK", "1-2-3 Kitahama", "Osaka"), ("Minato Kikai KK", "4-5-6 Shiba", "Tokyo")]
CN = [("上海云枫贸易有限公司", "SHANGHAI YUNFENG TRADING CO LTD", "88 Century Avenue", "Shanghai"),
      ("苏州锦河精密有限公司", "SUZHOU JINHE PRECISION CO LTD", "12 Xinghu Street", "Suzhou"),
      ("宁波海澜物流有限公司", "NINGBO HAILAN LOGISTICS CO LTD", "6 Beilun Road", "Ningbo")]
STAFF = ["Tan Wei Ling", "Muhammad Irfan", "Priya Nair", "Lim Jun Hao"]

PLANTED_A = {  # row: (change, expected codes)
    5: ({"Amount": "-1250.00"}, {"E02"}), 9: ({"BenefBankBIC": "AAAASGS"}, {"E04"}),
    14: ({"BenefName": "Müller & Söhne GmbH"}, {"W02"}), 18: ({"PayRef": "HCSG/2026/018"}, {"E11"}),
    21: ({"PayRef": "HCSG20261230INV00020"}, {"E07"}), 27: ({"BenefCity": ""}, {"E09"}),
    30: ({"DebitAcct": "0010001001"}, {"E13"}), 33: ({"Amount": "850000.50"}, {"E02"}),
    35: ({"ValueDate": "2026-12-31"}, {"W01"}), 2: ({"BenefAcct": "301-889901"}, set()), 24: ({"BenefAcct": "774109904"}, set())}
PLANTED_B = {
    3: ({"付款用途": ""}, {"E06"}), 6: ({"收款人英文名称": "苏州锦河精密有限公司"}, {"E05"}),
    8: ({"发票号": "发票 2026-118"}, {"W02"}), 11: ({"付款日期": "2027年1月1日"}, {"W01"}),
    13: ({"费用承担": "客户"}, {"E10"}), 7: ({"金额": "2,900,000.00"}, set())}


def _write(path, head, rows, trailer):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows([r[h] for h in head] for r in rows)
        w.writerow(trailer)


def _total(values):
    return sum(Decimal(v.replace(",", "")) for v in values)


def make():
    rnd, a, b = random.Random(20261230), [], []
    money = lambda low, high: f"{rnd.randint(low * 100, high * 100) / 100:.2f}"
    digits = lambda n: "".join(rnd.choice("123456789") for _ in range(n))
    for i in range(1, 37):
        row = {"PayRef": f"HCSG20261230INV{i:05d}", "ValueDate": "2026-12-30", "Purpose": "GOODS", "Priority": "NORMAL",
               "Charges": "", "InvoiceRef": f"INV {88100 + i}", "BenefAcct": digits(9)}
        if i <= 16:
            name, addr = rnd.choice(SG)
            row |= {"DebitAcct": "0010001001", "Ccy": "SGD", "Amount": money(300, 40000), "BenefName": name, "BenefAddr": addr,
                    "BenefBankBIC": rnd.choice(["AAAASGSG", "FFFFSGSGXXX"]), "BenefCity": "Singapore", "BenefCtry": "SG"}
            if i in (11, 12, 15):
                row["Priority"] = "URGENT"
            if i == 12:
                row["Amount"] = "268400.00"  # urgent and above the FAST limit: RTGS
        elif i <= 20:
            row |= {"DebitAcct": "0010001001", "Ccy": "SGD", "Amount": money(3000, 9000), "BenefName": STAFF[i - 17], "BenefAddr": "",
                    "BenefBankBIC": "AAAASGSG", "BenefCity": "", "BenefCtry": "SG", "Purpose": "SALARY", "InvoiceRef": "DEC 2026 PAYROLL"}
        elif i <= 31:
            name, addr, city = rnd.choice(US)
            row |= {"DebitAcct": "0010002002", "Ccy": "USD", "Amount": money(2000, 60000), "BenefName": name, "BenefAddr": addr,
                    "BenefBankBIC": "DDDDUS33", "BenefCity": city, "BenefCtry": "US", "Charges": rnd.choice(["SHA", "OUR"])}
        else:
            name, addr, city = rnd.choice(JP)
            row |= {"DebitAcct": "0010004004", "Ccy": "JPY", "Amount": str(rnd.randint(80, 900) * 1000), "BenefName": name, "BenefAddr": addr,
                    "BenefBankBIC": "CCCCJPJT", "BenefCity": city, "BenefCtry": "JP", "Charges": "SHA", "ValueDate": "2027-01-04"}
        a.append(row | PLANTED_A.get(i, ({},))[0])
    for i in range(1, 15):
        zh, en, addr, city = rnd.choice(CN)
        row = dict(zip(B_HEAD, [f"SHHC20261230FK{i:04d}", "2026/12/30", "0010003003", "人民币", f"{float(money(5000, 90000)):,.2f}", zh, en,
                                f"6222 {digits(4)} {digits(4)} {digits(4)}", "BBBBCNSH", addr, city, "中国", "共同", "否",
                                rnd.choice(["货物贸易", "服务贸易"]), f"2026-{100 + i}"]))
        b.append(row | PLANTED_B.get(i, ({},))[0])
    _write(ROOT / "samples/erp_export.csv", A_HEAD, a, ["TRAILER", len(a), _total(r["Amount"] for r in a)])
    _write(ROOT / "samples/shanghai_template.csv", B_HEAD, b, ["合计", len(b), _total(r["金额"] for r in b)])
