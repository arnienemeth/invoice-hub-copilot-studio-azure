# Workflow: AR Daily Check

Runs on a schedule. A run with 8 reminders cost 6.63 credits. Keep it turned off when you do not need it.

1. **List rows** three times: Issued Invoices, Customers, Bank Transactions.
2. **HTTP POST** to `/api/ar-daily` with the header `Content-Type: application/json; charset=utf-8` and the body:

```text
{"invoices": @{body('Riadky_zoznamu')?['value']}, "customers": @{body('Riadky_zoznamu_2')?['value']}, "bank": @{body('Riadky_zoznamu_3')?['value']}}
```

3. **Loop 1, customers:** update risk score, level, reason, open and overdue amount.
4. **Loop 2, reminders:** send the e-mail, then store the reminder level and date. The next run sends only higher levels.
5. **Loop 3, invoiceUpdates:** update paid amount, payment date and status.
6. **Loop 4, bankMatches:** store the match result, so a payment is never counted twice.
7. **Teams message** with the summary.

![Teams messages](../screenshots/teams-alert-and-daily-summary.png)

In this project the reminders go only to an internal mailbox and the subject starts with `[DEMO to ...]`.

![Demo reminders](../screenshots/reminder-emails-demo.png)

The risk score in the app:

![Customer risk](../screenshots/power-app-customer-risk.png)

`List rows` returns a limited number of rows. Filter to open and recent invoices, or turn on paging, before using it with a large history.
