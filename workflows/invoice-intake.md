# Workflow: Invoice Intake

Starts when a file is added to the SharePoint library `Invoices`. One run costs about 1.4 credits.

![Workflow](../screenshots/workflow-invoice-intake.png)

The internal names of the steps depend on the language of the designer. `Riadky_zoznamu` is *List rows* and `Pridať_nový_riadok` is *Add a new row* in Slovak. Use the names from your own workflow.

## 1. Read the file

- Trigger: SharePoint **When a file is created (properties only)**
- SharePoint **Get file content**, file identifier from the trigger

![Upload](../screenshots/sharepoint-upload.png)

## 2. Call Azure (HTTP)

| Setting | Value |
|---|---|
| Method | POST |
| URI | `https://YOUR-FUNCTION-APP.azurewebsites.net/api/process-invoice` |
| Header `Content-Type` | `application/octet-stream` |
| Header `x-functions-key` | your host key |
| Query `fileName` | file name with extension from the trigger |
| Body | file content |

## 3. Parse JSON

Parses the response. The schema is in the exported solution.

## 4. Look for a duplicate

Dataverse **List rows**, table Incoming Invoices, row count 1, filter:

```text
cr2a8_invoicenumber eq '@{body('Parse_JSON')?['invoiceNumber']}' and cr2a8_supplier eq '@{body('Parse_JSON')?['supplier']}'
```

Two variables:

```text
Status:     if(greater(length(body('Riadky_zoznamu')?['value']),0),'Blocked',body('Parse_JSON')?['status'])
IssueCodes: if(greater(length(body('Riadky_zoznamu')?['value']),0),'DUPLICATE',body('Parse_JSON')?['issuesText'])
```

## 5. Store the invoice

Dataverse **Add a new row**, table Incoming Invoices.

## 6. Store the findings

A loop adds one row to Invoice Findings for each finding. The loop input combines the findings from the function with a duplicate found in step 4:

```text
union(coalesce(body('Parse_JSON')?['findings'],json('[]')),if(greater(length(body('Riadky_zoznamu')?['value']),0),json('[{"code":"DUPLICATE","severity":"critical","message":"Duplicate: the same supplier and invoice number were already received."}]'),json('[]')))
```

## 7. Alert or approval

If `Status` equals `Blocked`, a Teams message warns the finance team. Otherwise **Start and wait for an approval** sends the request, and the result is written back:

```text
if(equals(outputs('Start_and_wait_for_an_approval')?['body/outcome'],'Approve'),693420001,693420002)
```

![A run that ended with an alert](../screenshots/workflow-run-blocked-invoice.png)
