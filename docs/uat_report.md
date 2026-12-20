# UAT report

55 of 55 cases passed. Expected results were written by hand; `python -m pfc uat` runs them again.

| Case | Req. | Title | Given | Expected | Result |
|---|---|---|---|---|---|
| T01 | R01 | ERP row: normal SGD payment | Standard payment, no change | codes = none<br>rail = GIRO<br>PmtTpInf/CtgyPurp/Prtry = OTHR<br>CdtTrfTxInf/PmtId/EndToEndId = HCSG20261230INV09001<br>CdtTrfTxInf/CdtrAcct/Id/Othr/Id = 1234567890<br>CdtTrfTxInf/CdtrAgt/FinInstnId/BICFI = AAAASGSGXXX<br>not in the message: SvcLvl, ChrgBr, UETR | Pass |
| T02 | R02 | Chinese row: codes are translated | Standard payment, no change | codes = none<br>rail = TT<br>CdtTrfTxInf/Amt/InstdAmt = 12500.00<br>CdtTrfTxInf/PmtTpInf/CtgyPurp/Prtry = CGODDR<br>CdtTrfTxInf/ChrgBr = SHAR<br>CdtTrfTxInf/Cdtr/PstlAdr/Ctry = CN<br>CdtTrfTxInf/Cdtr/Nm = SHANGHAI YUNFENG TRADING CO LTD | Pass |
| T03 | R02 | Chinese row: full-width digits and a Chinese date | 金额 = １２，５００．００<br>付款日期 = 2026年12月30日 | codes = none<br>CdtTrfTxInf/Amt/InstdAmt = 12500.00<br>ReqdExctnDt/Dt = 2026-12-30 | Pass |
| T04 | R01 | Mandatory field is empty | BenefAcct = (empty) | codes = E01 | Pass |
| T05 | R05 | Urgent, exactly SGD 200,000 | Priority = URGENT<br>Amount = 200000.00 | codes = none<br>rail = FAST<br>PmtTpInf/SvcLvl/Cd = URNS<br>not in the message: InstrPrty | Pass |
| T06 | R05 | Urgent, SGD 200,000.01 | Priority = URGENT<br>Amount = 200000.01 | codes = none<br>rail = RTGS<br>PmtTpInf/SvcLvl/Cd = URGP<br>PmtTpInf/InstrPrty = HIGH<br>CdtTrfTxInf/ChrgBr = SHAR | Pass |
| T07 | R05 | Payroll | Purpose = SALARY | codes = none<br>rail = GIRO<br>PmtTpInf/CtgyPurp/Cd = SALA<br>not in the message: CtgyPurp/Prtry | Pass |
| T08 | R05 | USD to a bank in Singapore is a TT | DebitAcct = 0010002002<br>Ccy = USD | codes = none<br>rail = TT | Pass |
| T09 | R06 | CNY to China without a purpose | 付款用途 = (empty) | codes = E06 | Pass |
| T10 | R06 | CNY to China with the payroll purpose | 付款用途 = 工资 | codes = E06 | Pass |
| T11 | R06 | CNY to China for services | 付款用途 = 服务贸易 | codes = none<br>CdtTrfTxInf/PmtTpInf/CtgyPurp/Prtry = CSTRDR | Pass |
| T12 | R07 | GIRO on a Saturday moves to Monday | ValueDate = 2027-01-02 | codes = W01<br>value_date = 2027-01-04<br>execution_date = 2027-01-04 | Pass |
| T13 | R07 | FAST on a Saturday does not move | ValueDate = 2027-01-02<br>Priority = URGENT | codes = none<br>rail = FAST<br>value_date = 2027-01-02 | Pass |
| T14 | R07 | CNY on the first day of Spring Festival | 付款日期 = 2027/2/5 | codes = W01<br>value_date = 2027-02-15 | Pass |
| T15 | R07 | CNY on a Sunday that is a working day in China | 付款日期 = 2027/1/31 | codes = W01<br>value_date = 2027-02-01 | Pass |
| T16 | R07 | USD on Presidents' Day | DebitAcct = 0010002002<br>Ccy = USD<br>BenefBankBIC = DDDDUS33<br>BenefCity = Chicago<br>BenefCtry = US<br>ValueDate = 2027-02-15 | codes = W01<br>value_date = 2027-02-16 | Pass |
| T17 | R07 | SGD on the Chinese New Year day in lieu | ValueDate = 2027-02-08 | codes = W01<br>value_date = 2027-02-09 | Pass |
| T18 | R08 | USD at the cut-off time | DebitAcct = 0010002002<br>Ccy = USD<br>BenefBankBIC = DDDDUS33<br>BenefCity = Chicago<br>BenefCtry = US | codes = none<br>value_date = 2026-12-30 | Pass |
| T19 | R08 | USD one minute after cut-off | DebitAcct = 0010002002<br>Ccy = USD<br>BenefBankBIC = DDDDUS33<br>BenefCity = Chicago<br>BenefCtry = US | codes = W01<br>value_date = 2026-12-31 | Pass |
| T20 | R08 | JPY for 31 December: Japanese banks are closed | DebitAcct = 0010004004<br>Ccy = JPY<br>Amount = 500000<br>BenefBankBIC = CCCCJPJT<br>BenefCity = Osaka<br>BenefCtry = JP<br>ValueDate = 2026-12-31 | codes = W01<br>execution_date = 2026-12-30<br>value_date = 2027-01-04 | Pass |
| T21 | R08 | JPY for 4 January, sent after cut-off | DebitAcct = 0010004004<br>Ccy = JPY<br>Amount = 500000<br>BenefBankBIC = CCCCJPJT<br>BenefCity = Osaka<br>BenefCtry = JP<br>ValueDate = 2027-01-04 | codes = W01<br>execution_date = 2027-01-04<br>value_date = 2027-01-05 | Pass |
| T22 | R07 | Value date in the past | ValueDate = 2026-12-29 | codes = E12 | Pass |
| T23 | R07 | Value date that does not exist | ValueDate = 2027-02-30 | codes = E12 | Pass |
| T24 | R07 | Value date more than 60 days ahead | ValueDate = 2027-03-01 | codes = E12 | Pass |
| T25 | R09 | JPY with decimals | DebitAcct = 0010004004<br>Ccy = JPY<br>Amount = 500000.50<br>BenefBankBIC = CCCCJPJT<br>BenefCity = Osaka<br>BenefCtry = JP<br>ValueDate = 2027-01-04 | codes = E02 | Pass |
| T26 | R03 | Amount in European format: the total cannot be checked | change: Amount = 12.500,00<br>trailer = TRAILER, 2, 25000.00 | stopped = E14 | Pass |
| T27 | R09 | Zero amount | Amount = 0.00 | codes = E02 | Pass |
| T28 | R11 | Accents and & in the name | BenefName = Müller & Söhne | codes = W02<br>CdtTrfTxInf/Cdtr/Nm = Muller and Sohne | Pass |
| T29 | R11 | Chinese characters in the beneficiary name | 收款人英文名称 = 上海云枫贸易有限公司 | codes = E05 | Pass |
| T30 | R11 | Chinese text in the invoice field is removed | 发票号 = 发票 2026-118 | codes = W02<br>CdtTrfTxInf/RmtInf/Ustrd = 2026-118 | Pass |
| T31 | R11 | Payment reference with a slash | PayRef = HCSG/2026/001 | codes = E11 | Pass |
| T32 | R12 | TT without a town | DebitAcct = 0010002002<br>Ccy = USD<br>BenefBankBIC = DDDDUS33<br>BenefCity = (empty)<br>BenefCtry = US | codes = E09 | Pass |
| T33 | R12 | GIRO without a town is accepted | BenefCity = (empty) | codes = none<br>rail = GIRO<br>not in the message: PstlAdr | Pass |
| T34 | R17 | Chinese company with a bank in Hong Kong | DebitAcct = 0010002002<br>Ccy = USD<br>BenefBankBIC = EEEEHKHH<br>BenefCity = Shenzhen<br>BenefCtry = CN | codes = W03 | Pass |
| T35 | R19 | USD payment from the SGD account | DebitAcct = 0010001001<br>Ccy = USD<br>BenefBankBIC = DDDDUS33<br>BenefCity = Chicago<br>BenefCtry = US | codes = E13 | Pass |
| T36 | R02 | Charges code not in the list | 费用承担 = 客户 | codes = E10 | Pass |
| T37 | R01 | Unknown debit account | DebitAcct = 0019999999 | codes = E08 | Pass |
| T38 | R01 | Currency that the bank does not offer | Ccy = XAU | codes = E03 | Pass |
| T39 | R01 | BIC with a missing character | BenefBankBIC = AAAASGS | codes = E04 | Pass |
| T40 | R13 | Two mistakes in one payment are both reported | BenefBankBIC = AAAASGS<br>Amount = -5 | codes = E02, E04 | Pass |
| T41 | R03 | Trailer count is too high | trailer = TRAILER, 3, 25000.00 | stopped = E14 | Pass |
| T42 | R03 | Trailer total differs by one cent | trailer = TRAILER, 2, 25000.01 | stopped = E14 | Pass |
| T43 | R01 | A column is missing | drop = Charges<br>trailer = TRAILER, 2, 25000.00 | stopped = E15 | Pass |
| T44 | R10 | Same reference twice: the first is sent, the second is held | trailer = TRAILER, 2, 25000.00 | codes per payment: none \| E07 | Pass |
| T45 | R10 | Reference was used in an earlier file | earlier = HCSG20261230INV09001<br>trailer = TRAILER, 2, 25000.00 | codes per payment: E07 \| E07 | Pass |
| T46 | R14 | Bank refuses: wrong account | status = RJCT<br>reason = AC01 | status = Rejected<br>meaning_zh = 收款账号错误<br>next_step_en = Check the account with the beneficiary and send again with a new reference | Pass |
| T47 | R14 | Bank refuses with a code we do not know | status = RJCT<br>reason = XT99 | status = Rejected<br>meaning_en = Code XT99<br>next_step_en = Ask the bank | Pass |
| T48 | R14 | Bank accepts | status = ACSP<br>reason = (empty) | status = Accepted<br>reason_code = (empty)<br>meaning_en = (empty) | Pass |
| T49 | R16 | Long reference is kept in field 86 | ccy = SGD<br>entry: amount = 12500.00; mark = DBIT; bank_ref = BK0000000012; e2e = HCSG20261230INV00012; name = MULLER AND SOHNE; text = INV 88123 | lines = :61:2612301230D12500,00NTRFNONREF//BK0000000012, :86:/EREF/HCSG20261230INV00012/NAME/MULLER AND SOHNE/REMI/INV 88123 | Pass |
| T50 | R16 | Short reference is also in field 61 | ccy = SGD<br>entry: amount = 12500.00; mark = DBIT; bank_ref = BK0000000012; e2e = INV00012; name = MULLER AND SOHNE; text = INV 88123 | lines = :61:2612301230D12500,00NTRFINV00012//BK0000000012 | Pass |
| T51 | R15 | JPY amount keeps the comma | ccy = JPY<br>entry: amount = 500000; mark = DBIT; bank_ref = BK0000000012; e2e = HCSG20261230INV00012; name = MULLER AND SOHNE; text = INV 88123 | lines = :61:2612301230D500000,NTRFNONREF//BK0000000012 | Pass |
| T52 | R15 | Bank charge | ccy = SGD<br>entry: amount = 30.00; mark = DBIT; bank_ref = BK0000000013; type = CHRG; text = TRANSFER CHARGES | lines = :61:2612301230D30,00NCHGNONREF//BK0000000013, :86:/REMI/TRANSFER CHARGES | Pass |
| T53 | R15 | Returned payment: reversal of a debit | ccy = SGD<br>entry: amount = 12500.00; mark = CRDT; bank_ref = BK0000000012; e2e = HCSG20261230INV00012; name = MULLER AND SOHNE; text = INV 88123; reversal = True | lines = :61:2612301230RD12500,00NTRFNONREF//BK0000000012 | Pass |
| T54 | R15 | Value date differs from the booking date | ccy = SGD<br>entry: amount = 12500.00; mark = DBIT; bank_ref = BK0000000012; e2e = HCSG20261230INV00012; name = MULLER AND SOHNE; text = INV 88123; value = 2026-12-31 | lines = :61:2612311230D12500,00NTRFNONREF//BK0000000012 | Pass |
| T55 | R10 | Held payment is corrected and sent again with the same reference | held_before: Amount = 0.00<br>trailer = TRAILER, 2, 25000.00 | codes per payment: none \| E07 | Pass |
