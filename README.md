# Payment file conversion: from company files to ISO 20022

A company pays from two kinds of files: a CSV from its ERP, and a template in Chinese from its Shanghai office. The bank takes ISO 20022 messages. This project is the work in between: requirements, a field mapping specification, test cases, and a program that follows the specification.

**Personal project. The company, the bank, the accounts and all payments are invented.**

```
ERP export (CSV, English) ──┐   check,       pain.001      simulated     pain.002 ──> list of answers (English, Chinese)
                            ├─> convert ──> (payments) ──>   bank    ──>
Shanghai template (Chinese) ┘     │                                      camt.053 ──> MT940 for the ERP
                                  └──> exception list (English, Chinese)
```

## Documents

| Document | Content |
|---|---|
| [Requirements](docs/requirements.md) | Today and after the change, 19 requirements, scope, decisions with reasons, open questions |
| [Mapping specification](docs/mapping_specification.md) ([Excel](docs/mapping_specification.xlsx)) | 55 mapping rows for three conversions, code lists, value-date rules, error codes |
| [UAT report](docs/uat_report.md) | 55 test cases with expected results written by hand |

The program reads its code lists, error texts and test cases from the same files in `spec/` that the documents are made from. A test compares the message with the mapping: every element in the pain.001 output must have a row, and every row must appear in the output.

## Result with the sample files

50 payments in two files, with 10 mistakes planted on purpose:

| | Payments |
|---|---|
| In the source files | 50 |
| Held before sending, each with a reason | 10 |
| Sent to the simulated bank | 40 |
| Rejected by the bank (planted: wrong account, closed account, not enough money) | 3 |
| Accepted, and found on the MT940 statement with the same amount | 37 |

All five XML files are valid against the published ISO 20022 schemas.

## Rules worth a look

- **Payment type.** SGD inside Singapore goes by GIRO, urgent payments by FAST up to S$200,000 and by RTGS above. Everything else is a telegraphic transfer.
- **Value dates.** Both Singapore and the currency's home country must be open. A CNY payment for 5 February 2027 moves to 15 February, because of Spring Festival. Sunday 31 January is a working day in China, but Singapore is closed.
- **CNY to China** needs a purpose code, for example `CGODDR` for goods.
- **References.** MT940 has room for 16 characters. Our references have 20, so the full reference goes to field 86 and is never cut.
- **Sending again.** A held payment can be corrected and sent with the same reference. A reference that was sent once is refused.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pfc schemas   # download the ISO 20022 schemas
.venv/bin/python -m pfc demo      # both files through the whole round trip, results in out/
.venv/bin/python -m pfc uat       # the 55 test cases
.venv/bin/python -m pytest        # all tests
.venv/bin/python -m pfc book      # make the documents again
```

## Limits

- The bank is simulated. A real bank has its own version of the messages, and its own cut-off times and code lists.
- Cut-off times and lead days are invented. The calendars end on 31 March 2027; later dates are refused.
- A purpose code for CNY is sent in the category purpose, as in the ANZ guide below. Other banks want it elsewhere.
- MT940 has no common standard for field 86. This project uses `/EREF/`, `/NAME/` and `/REMI/`.
- Sending files to a bank, signatures, approvals and sanctions checks are not part of it.

## Sources

- [ANZ, Payment initiating using ISO 20022 messages, Singapore](https://www.anz.com/content/dam/anzcom/documents/pdf/corporate/transactive/resources/payment-using-iso20022-singapore.pdf): FAST, GIRO (ACH), RTGS and cross-border fields, purpose codes for China. ANZ uses pain.001.001.03; this project uses version 09.
- [ABS, FAST](https://abs.org.sg/consumer-banking/fast): limit of S$200,000 for each transaction.
- MT940 field layout: [ING](https://business.ing.ro/ing2/ingdocuments/MT940-MT942-file-formats.pdf).
- Holidays: [Ministry of Manpower](https://www.mom.gov.sg/employment-practices/public-holidays) (Singapore), State Council notice of 5 November 2026 (China), [Bank of Japan](https://www.boj.or.jp/en/about/outline/holi.htm), [Federal Reserve](https://www.frbservices.org/about/holiday-schedules).
- Schemas: ISO 20022, from an unaltered copy in [pyiso20022](https://github.com/phoughton/pyiso20022). They are downloaded and not kept here.
