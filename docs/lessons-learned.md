# Lessons learned

## Dataverse and Power Apps

- **The "create table from file" wizard imports only the first 20 rows.** It also builds choice columns from those rows, so rare values are missing. Import the rest separately and check the choices.
- **Imported dates can shift by one day.** Dataverse returned local midnight in UTC: 16 November became `2026-11-15T23:00:00Z`. The function corrects this, and the personal time zone in the app must be set.
- **Imported columns are not available in view filters** until "Enable in advanced find" is turned on.
- **A system dashboard was published but never appeared in the app.** The cause was not found. A personal dashboard created in the running app works.

## Workflows

- **Send files as binary.** A JSON body with file content was rejected. `application/octet-stream` with the file name in the query works.
- **Add `charset=utf-8` to JSON requests.** Without it, Slovak characters caused the JSON to be cut off.
- **A function key opens one function, a host key opens all of them.** The wrong one returns 401.
- **Selecting a value from a list can create an extra loop.** Writing the expression by hand avoids it.
- **If/else branches do not join again.** Calculate values in variables before the branch.
- **Test the output before connecting e-mail.** The first test of the receivables check produced 167 false reminders because one date column had a different name. No e-mail was sent.
- **A duplicate found by the workflow had no finding record.** The function cannot see earlier invoices, so the workflow finds the duplicate, but only findings from the function were stored. The agent noticed the missing record. It is fixed and tested, see [the expression](../workflows/invoice-intake.md#6-store-the-findings).

## Agent

- **Put exact column names in the instructions** and turn off schema lookup. Each test question then needed one or two queries.
- **An instruction is a request, a disabled tool is a guarantee.** Write tools are turned off.
- **Say precisely what "past due" means.** The first answer missed one of four past-due invoices. One added sentence fixed it.

## Document reading

- The free tier limits the number of calls per minute, so the code waits and tries again.
- The label printed on the invoice was more reliable for the VAT ID than the field returned by the model.
