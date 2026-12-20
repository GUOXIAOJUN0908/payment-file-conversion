# Mapping specification

The same content is in [mapping_specification.xlsx](mapping_specification.xlsx), with code lists, calendars and test cases.
Both are made from the files in `spec/`, which the program also reads. Do not edit them by hand.

## A. Source files to pain.001.001.09

Paths are below `Document/CstmrCdtTrfInitn`.

| Row | ERP field | Shanghai template field | Target path in pain.001 | Status | Rule | Example, result | Error codes | Requirement |
|---|---|---|---|---|---|---|---|---|
| M01 | (generated) | (generated) | GrpHdr/MsgId | Mandatory | Customer id + submission date and time + source letter. | HCSG202612301030A |  | R04 |
| M02 | (generated) | (generated) | GrpHdr/CreDtTm | Mandatory | Submission time, Singapore. | 2026-12-30T10:30:00 |  | R04 |
| M03 | (calculated) | (calculated) | GrpHdr/NbOfTxs | Mandatory | Number of accepted payments in the file. | 29 |  | R04 |
| M04 | (calculated) | (calculated) | GrpHdr/CtrlSum | Mandatory | Sum of all amounts, regardless of currency. | 2409918.30 |  | R04 |
| M05 | (bank profile) | (bank profile) | GrpHdr/InitgPty/Nm | Mandatory | Customer name registered with the bank. | HARBOUR COMPONENTS PTE LTD |  | R04 |
| M06 | (bank profile) | (bank profile) | GrpHdr/InitgPty/Id/OrgId/Othr/Id | Mandatory | Customer id given by the bank. | HCSG |  | R04 |
| M07 | (generated) | (generated) | PmtInf/PmtInfId | Mandatory | MsgId + running number. One block per debit account, payment type and execution date. | HCSG202612301030A-001 |  | R04 |
| M08 | (constant) | (constant) | PmtInf/PmtMtd | Mandatory | Always TRF. | TRF |  | R04 |
| M09 | (constant) | (constant) | PmtInf/BtchBookg | Mandatory | Always false: one statement entry per payment, so the ERP can match each one. | false |  | R16 |
| M10 | (calculated) | (calculated) | PmtInf/NbOfTxs | Mandatory | Payments in the block. | 2 |  | R04 |
| M11 | (calculated) | (calculated) | PmtInf/CtrlSum | Mandatory | Sum of the block. | 41871.42 |  | R04 |
| M12 | Priority, Amount, BenefBankBIC | 加急, 金额, 收款银行BIC | PmtInf/PmtTpInf/InstrPrty | Conditional | HIGH for RTGS. Not sent for the other types. | HIGH |  | R05 |
| M13 | Priority, Amount, BenefBankBIC | 加急, 金额, 收款银行BIC | PmtInf/PmtTpInf/SvcLvl/Cd | Conditional | URNS for FAST, URGP for RTGS. Not sent for GIRO and TT. | URNS |  | R05 |
| M14 | Purpose | 付款用途 | PmtInf/PmtTpInf/CtgyPurp/Cd | Conditional | SALA for payroll in SGD. Payroll is kept in its own block. | SALA |  | R05 |
| M15 | Purpose | 付款用途 | PmtInf/PmtTpInf/CtgyPurp/Prtry | Conditional | OTHR for SGD payments inside Singapore that are not payroll. | OTHR |  | R05 |
| M16 | ValueDate | 付款日期 | PmtInf/ReqdExctnDt/Dt | Mandatory | Execution date after the value-date rules (sheet 'Value dates'). | 2026-12-31 | E12, W01 | R07, R08 |
| M17 | (bank profile) | (bank profile) | PmtInf/Dbtr/Nm | Mandatory | Customer name registered with the bank. | HARBOUR COMPONENTS PTE LTD |  | R04 |
| M18 | DebitAcct | 付款账号 | PmtInf/DbtrAcct/Id/Othr/Id | Mandatory | Must be one of the customer's accounts. | 0010001001 | E01, E08 | R01, R02 |
| M19 | Ccy | 币种 | PmtInf/DbtrAcct/Ccy | Mandatory | Currency of the debit account. Must equal the payment currency (phase 1). | CNY | E03, E13 | R19 |
| M20 | (bank profile) | (bank profile) | PmtInf/DbtrAgt/FinInstnId/BICFI | Mandatory | The bank's own BIC. | EXMPSGSGXXX |  | R04 |
| M21 | (generated) | (generated) | PmtInf/CdtTrfTxInf/PmtId/InstrId | Mandatory | Row number in the source file, so a user can find the row. | A-00012 |  | R13 |
| M22 | PayRef | 付款编号 | PmtInf/CdtTrfTxInf/PmtId/EndToEndId | Mandatory | Copied unchanged. Comes back in pain.002 and the statement, so it is the key for matching. | HCSG20261230INV00012 | E01, E07, E11 | R10, R16 |
| M23 | (generated) | (generated) | PmtInf/CdtTrfTxInf/PmtId/UETR | Conditional | For TT only: tracks the payment between banks. | 2f513c13-f958-4f4b-ba8a-63f4d1f92f0c |  | R04 |
| M24 | Purpose | 付款用途 | PmtInf/CdtTrfTxInf/PmtTpInf/CtgyPurp/Prtry | Conditional | CNY to a beneficiary in China only: see sheet 'Code lists'. | CGODDR | E06 | R06 |
| M25 | Amount | 金额 | PmtInf/CdtTrfTxInf/Amt/InstdAmt | Mandatory | Plain number, no thousands separators. Full-width digits are converted. JPY without decimals. | 12500.00 | E01, E02 | R09 |
| M26 | Ccy | 币种 | PmtInf/CdtTrfTxInf/Amt/InstdAmt/@Ccy | Mandatory | Translated from Chinese for template B. | USD | E01, E03 | R01, R02 |
| M27 | Charges | 费用承担 | PmtInf/CdtTrfTxInf/ChrgBr | Conditional | TT and RTGS only. OUR = DEBT, SHA = SHAR, BEN = CRED; empty = SHAR. | DEBT | E10 | R02 |
| M28 | BenefBankBIC | 收款银行BIC | PmtInf/CdtTrfTxInf/CdtrAgt/FinInstnId/BICFI | Mandatory | 8 characters are extended with XXX. | AAAASGSGXXX | E01, E04, W03 | R01, R17 |
| M29 | BenefName | 收款人英文名称 | PmtInf/CdtTrfTxInf/Cdtr/Nm | Mandatory | Cleaned (sheet 'Character rules'). Template B also has the Chinese name, which is not sent. | Muller and Sohne | E01, E05, W02 | R11 |
| M30 | BenefCity | 城市 | PmtInf/CdtTrfTxInf/Cdtr/PstlAdr/TwnNm | Conditional | Mandatory for TT. | Osaka | E09 | R12 |
| M31 | BenefCtry | 国家 | PmtInf/CdtTrfTxInf/Cdtr/PstlAdr/Ctry | Conditional | Mandatory for TT. Translated from Chinese for template B. | CN | E09, W03 | R12 |
| M32 | BenefAddr | 收款人地址 | PmtInf/CdtTrfTxInf/Cdtr/PstlAdr/AdrLine | Optional | Street only. Town and country must not be repeated here. | 1-2-3 Kitahama | W02 | R12 |
| M33 | BenefAcct | 收款人账号 | PmtInf/CdtTrfTxInf/CdtrAcct/Id/Othr/Id | Mandatory | Spaces and hyphens removed. | 1234567890 | E01 | R01 |
| M34 | InvoiceRef | 发票号 | PmtInf/CdtTrfTxInf/RmtInf/Ustrd | Optional | Cleaned and cut at 140 characters (W02 when cut). | INV 88123, 88124 | W02 | R11 |

## B. pain.002.001.10 to the list for users

Paths are below `Document/CstmrPmtStsRpt`.

| Row | Source path | Column | Rule | Example |
|---|---|---|---|---|
| S01 | OrgnlGrpInfAndSts/OrgnlMsgId | message_id | Copied. Must be a file we sent. | HCSG202612301030A |
| S02 | OrgnlPmtInfAndSts/TxInfAndSts/OrgnlEndToEndId | pay_ref | Copied. | HCSG20261230INV00012 |
| S03 | OrgnlPmtInfAndSts/TxInfAndSts/TxSts | status | ACSP, ACCP or ACSC = Accepted; PDNG = Pending; RJCT = Rejected. Any other code is shown as Unknown. | Rejected |
| S04 | OrgnlPmtInfAndSts/TxInfAndSts/StsRsnInf/Rsn/Cd | reason_code | Copied; empty when accepted. | AC01 |
| S05 | (code list) | meaning_en, meaning_zh | From sheet 'Code lists'. An unknown code is shown as it is, with 'ask the bank'. | Account number is wrong |
| S06 | (code list) | next_step_en, next_step_zh | From sheet 'Code lists'. | Correct the account and send again with a new reference |

## C. camt.053.001.08 to MT940

Paths are below `Document/BkToCstmrStmt`.

| Row | Source path | Field | Format | Rule | Example |
|---|---|---|---|---|---|
| D01 | Stmt/Id | 20 | 16x | Last 16 characters. | :20:ST2026123000011 |
| D02 | Stmt/Acct/Id/Othr/Id | 25 | 35x | Copied. | :25:0010001001 |
| D03 | Stmt/ElctrncSeqNb | 28C | 5n/5n | Statement number / page 1. | :28C:00001/001 |
| D04 | Stmt/Bal[Tp=OPBD] | 60F | 1!a6!n3!a15d | C or D, date, currency, amount with a decimal comma. | :60F:C261230SGD5000000,00 |
| D05 | Ntry/ValDt/Dt, Ntry/BookgDt/Dt | 61, dates | 6!n4!n | Value date YYMMDD, then booking date MMDD. | :61:2612301230 |
| D06 | Ntry/CdtDbtInd, Ntry/RvslInd | 61, mark | 2a | DBIT = D, CRDT = C; with a reversal RC or RD. | D |
| D07 | Ntry/Amt | 61, amount | 15d | Decimal comma, always present; no thousands separators. JPY 5000 = 5000, | 12500,00 |
| D08 | Ntry/BkTxCd/Domn/Fmly/SubFmlyCd | 61, type | 1!a3!c | CHRG = NCHG, all others NTRF. | NTRF |
| D09 | NtryDtls/TxDtls/Refs/EndToEndId | 61, reference | 16x | Up to 16 characters are copied. Longer references are NOT cut: NONREF is sent and the full reference goes to field 86. | NONREF |
| D10 | Ntry/AcctSvcrRef | 61, bank reference | //16x | Copied. | //BK0000000012 |
| D11 | NtryDtls/TxDtls/Refs/EndToEndId | 86, /EREF/ | 6*65x | Full reference, up to 35 characters. | /EREF/HCSG20261230INV00012 |
| D12 | NtryDtls/TxDtls/RltdPties/Cdtr or Dbtr/Pty/Nm | 86, /NAME/ | 6*65x | Name of the other party. | /NAME/MULLER AND SOHNE |
| D13 | NtryDtls/TxDtls/RmtInf/Ustrd | 86, /REMI/ | 6*65x | Remittance text. Cut at the end of line 6. | /REMI/INV 88123 |
| D14 | Stmt/Bal[Tp=CLBD] | 62F | 1!a6!n3!a15d | As field 60F. | :62F:C261230SGD4915790,00 |
| D15 | Stmt/Bal[Tp=CLAV] | 64 | 1!a6!n3!a15d | As field 60F; left out when the bank does not send it. | :64:C261230SGD4915790,00 |

## D. Value dates

| Rule | Text | Example |
|---|---|---|
| V1 | The date in the source file is the day the beneficiary should have the money (value date). | 2026-12-31 |
| V2 | A good day is Monday to Friday, with no holiday in Singapore and none in the currency's home country (USD: US, CNY: China, JPY: Japan). | CNY: 5 to 14 February 2027 are not good days; 15 February is |
| V3 | A date that is not a good day moves to the next good day, with warning W01. | JPY 31 December 2026 moves to 4 January 2027 |
| V4 | China's make-up working days fall on weekends. Singapore is closed then, so they are not good days. | Sunday 31 January 2027 moves to Monday 1 February |
| V5 | Lead days: the execution date is this many good days before the value date (JPY 1, others 0). | JPY value 4 January 2027 is sent on 30 December 2026 |
| V6 | A payment that arrives after the cut-off time cannot start before the next good day. At the exact cut-off time it is still in time. | USD at 17:00 goes today; at 17:01 the next good day |
| V7 | FAST runs all day and every day: no cut-off, no holidays. | FAST on Saturday 2 January 2027 is not moved |
| V8 | A date in the past, or more than 60 days ahead, is held (E12). | Submitted 30 December 2026, date 29 December 2026 |

## E. Error codes

| Code | Level | Meaning | 说明 |
|---|---|---|---|
| E01 | Hold | Mandatory field is empty | 必填项为空 |
| E02 | Hold | Amount is not valid for the currency | 金额不符合该币种的格式 |
| E03 | Hold | Currency is not supported | 不支持该币种 |
| E04 | Hold | BIC is not valid | 银行 BIC 格式错误 |
| E05 | Hold | Beneficiary name must be in Latin letters | 收款人名称必须使用英文或拼音 |
| E06 | Hold | Purpose is needed for CNY payments to China | 向中国付人民币必须填写付款用途 |
| E07 | Hold | Payment reference was already used | 付款编号重复 |
| E08 | Hold | Debit account is not known | 付款账号不存在 |
| E09 | Hold | Town and country of the beneficiary are needed | 必须填写收款人城市和国家 |
| E10 | Hold | Charges code is not valid | 费用承担方式填写错误 |
| E11 | Hold | Payment reference has characters or a length that are not allowed | 付款编号含有不允许的字符或超过长度 |
| E12 | Hold | Value date is not valid, is in the past or is too far ahead | 付款日期无效、已过去或太远 |
| E13 | Hold | Debit account has another currency | 付款账户与付款币种不一致 |
| E14 | Stop file | Count or total cannot be confirmed | 文件的笔数或总金额无法核对一致 |
| E15 | Stop file | Columns are missing or not known | 文件列缺失或无法识别 |
| W01 | Warning | Value date was moved | 付款日期已顺延 |
| W02 | Warning | Text was cleaned or cut | 文字已清理或截断 |
| W03 | Warning | Beneficiary and bank are in different countries | 收款人与收款银行不在同一国家 |
