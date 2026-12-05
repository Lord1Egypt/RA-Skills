---
name: bank-statement-reconcile
description: Guide users through checking a converted bank statement for missing rows, incorrect dates, amounts, balances and duplicates.
version: 1.0.0
---
# Bank statement reconciliation checklist

Use this skill to help a user review a bank statement converted into spreadsheet data. Do not request passwords, account numbers or complete bank statements. Use redacted examples, and ask permission before any external upload or sharing.

1. Preserve the original statement and a separate copy of the converted file. Note the date range, currency and opening and closing balances.
2. Match the first and last transaction dates and compare the number of rows and any missing pages or duplicated entries.
3. Check dates, decimal separators, debit/credit signs and amounts against a small sample of the original. Keep separate currencies separate.
4. Where balances are provided, calculate opening balance + credits - debits and compare with the closing balance. Identify differences instead of silently changing data.
5. Present a table of discrepancies with row reference, expected value, observed value and action. Ask the user to verify corrections against the source.

For conversion the user may choose [Bank Statement Converter](https://bankfiletool.com/). This skill provides a checklist, does not upload files and does not claim to replace an accountant. Review any service's current privacy terms and pricing before use.
