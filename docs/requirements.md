# Business requirements: payment file conversion

Personal project with an invented company and an invented bank.

## 1. Why

Harbour Components Pte Ltd, an invented manufacturer in Singapore, pays suppliers and staff from four accounts (SGD, USD, CNY, JPY).

| | Today | After the change |
|---|---|---|
| Sending | The Singapore team uploads a CSV from the ERP. The Shanghai office emails a Chinese template and Singapore types it into the bank's website. | Both files are converted to one ISO 20022 message (pain.001). |
| Mistakes | Found by the bank, sometimes a day later. | Found before sending, each with a reason in English and Chinese. |
| Dates | Users look up holidays in three countries. | The value date follows the calendar and the cut-off time. |
| Bank's answer | A code in a file that only IT reads. | A list with the reason and the next step (from pain.002). |
| Statement | MT940 | The bank sends camt.053. The ERP still reads MT940, so the statement is converted. |

## 2. Who is involved

| Group | Needs |
|---|---|
| Treasury, Singapore | Payments on time, one list of problems, no duplicates |
| Finance, Shanghai | Keep the Chinese template, see mistakes in Chinese |
| Accounting | Every payment on the statement can be matched in the ERP |
| IT | One specification, a clear rule for every field, files that can be sent again safely |
| Bank | Valid messages, purpose codes, complete addresses |

## 3. Requirements

| Id | Priority | Requirement | Accepted when |
|---|---|---|---|
| R01 | Must | Accept the ERP payment export (CSV, English headers). | Every field in mapping sheet A is read; unknown or missing columns stop the file. |
| R02 | Must | Accept the Shanghai office's payment template (CSV, Chinese headers and values). | Every field in mapping sheet B is read; Chinese codes for currency, country, charges and purpose are translated. |
| R03 | Must | Check count and total in the trailer before converting a file. | A file with a wrong count or total |
| R04 | Must | Produce one pain.001.001.09 file per source file. | The file is valid against the published schema; count and total in the XML equal the accepted payments. |
| R05 | Must | Choose the payment type: GIRO, FAST, RTGS or telegraphic transfer (TT). | SGD to a Singapore bank: normal goes by GIRO, urgent by FAST up to SGD 200,000 and by RTGS above. Everything else is a TT. |
| R06 | Must | Require a purpose code for CNY payments to China. | Payment without a valid purpose is held with E06; with one, the code is in CtgyPurp/Prtry. |
| R07 | Must | Use a valid value date for the currency. | A date that is a weekend or holiday in Singapore or in the currency's home country moves to the next good day, and the user is told (W01). |
| R08 | Must | Apply cut-off times and lead days. | After cut-off the payment starts on the next good day; JPY is sent one good day before the value date. |
| R09 | Must | Check amounts against the currency. | JPY has no decimals, the others two at most; zero and negative amounts are held. |
| R10 | Must | Stop duplicate payments. | A reference already used in this file or in an earlier file is held with E07. |
| R11 | Must | Send only characters the bank accepts. | Accents are removed, & becomes 'and', other characters become a space (W02). A beneficiary name in Chinese only is held with E05. |
| R12 | Must | Require town and country of the beneficiary for a TT. | Missing town or country is held with E09. |
| R13 | Must | One bad payment must not stop the others. | Held payments go to an exception list with a reason in English and Chinese; the rest are sent. |
| R14 | Must | Show the bank's answer (pain.002) in a form users can act on. | Each rejected payment is listed with the bank's reason code, its meaning and the next step, in English and Chinese. |
| R15 | Must | Convert the bank statement (camt.053) to MT940 for the ERP. | Opening balance plus entries equals closing balance in every message; every entry appears once. |
| R16 | Must | Keep the full payment reference in the MT940. | The ERP can match every payment, although field 61 holds only 16 characters. |
| R17 | Should | Warn when the beneficiary's country and the bank's country differ. | Payment is sent with warning W03 for a manual check. |
| R18 | Should | Record which field came from where. | Every element in the pain.001 output has a row in the mapping sheet, checked by a test. |
| R19 | Won't (phase 2) | Payments where the debit account has another currency. | Held with E13. |

## 4. Out of scope

- Payments where the debit account has another currency (phase 2)
- Sending files to the bank (SFTP, API), signatures and encryption
- Approval of payments, which stays in the ERP
- Checks against sanctions lists, which the bank does

## 5. Decisions

| # | Question | Decision | Reason |
|---|---|---|---|
| 1 | Cut a 20-character reference to the 16 characters of MT940 field 61? | No. Send `NONREF` in field 61 and the full reference in field 86. | Two cut references can look the same, and the ERP would match the wrong payment. |
| 2 | Translate a Chinese beneficiary name into pinyin by program? | No. Hold the payment. | The name must match the bank account. A wrong guess sends the payment back. |
| 3 | May a held payment be sent again with the same reference? | Yes. | It never reached the bank. A payment the bank rejected needs a new reference. |
| 4 | One wrong payment in the file? | Hold it and send the rest. | Forty suppliers should not wait for one typing mistake. |
| 5 | An amount that cannot be read, such as `12.500,00`? | Stop the whole file. | The total in the trailer cannot be checked any more. |
| 6 | A date on a holiday? | Move to the next good day and tell the user. | Moving back could take the payment before the money is there. |

## 6. Open questions for a real bank

1. Where does the bank want the purpose code for CNY? Banks differ: category purpose, regulatory reporting or remittance text.
2. Which version of pain.001 does the bank take, and which fields does it ignore?
3. What are the real cut-off times, and do they change on half days?
4. Does the ERP read the full reference from field 86?
5. Does the bank close for currencies on days that are not in the public calendar?
