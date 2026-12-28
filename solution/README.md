# Power Platform solution

`InvoiceHub_1_0_0_2_sanitized.zip` is an unmanaged solution with 8 tables, the Invoice Hub app, 4 charts, a dashboard, the Finance Assistant agent, 3 workflows and their connection references. It contains no data.

The function keys, e-mail address, function address and SharePoint address were replaced with placeholders. **Importing this sanitized file into another environment has not been tested.**

After import:

1. Create the connections: SharePoint, Dataverse, Approvals, Teams, Outlook.
2. In Invoice Intake, select your SharePoint site and library.
3. In both workflows, replace `YOUR-FUNCTION-APP`, `<YOUR_FUNCTION_KEY>` and `finance@yourcompany.com`.
4. Leave AR Daily Check turned off until you have tested it.
