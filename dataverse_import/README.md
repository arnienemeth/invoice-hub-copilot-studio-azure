# Import files

Fictitious data for the seven business tables. Import in the order of the file numbers.

The Power Apps wizard **Create table with data from a file** reads only the first 20 rows. For Incoming Invoices (62 rows) and Issued Invoices (177 rows), import the remaining rows into the existing table and check that the choice columns contain all values.

| Column | Values |
|---|---|
| Approval Status | Ready for Approval, Needs Review, Blocked, Approved, Rejected |
| Payment Status | Paid, Open, Overdue |
| Severity | high, critical, medium |

The numeric codes behind the choices can differ in your environment. Update them in the workflows, in `ar_engine.py` and in the agent instructions.
