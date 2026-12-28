# Setup guide

You need an Azure subscription, a Power Platform environment with Dataverse, Copilot Studio (pay-as-you-go is enough) and Microsoft 365 with SharePoint and Teams. Set a **budget alert in Azure Cost Management first**.

## 1. Azure services

1. Create a resource group. This project used Sweden Central.
2. Create **Document Intelligence**. The F0 tier has 500 free pages a month and is slower.
3. Create **Azure OpenAI** and deploy `gpt-4.1-mini` with the name `invoice-mini`.
4. Copy `.env.example` to `.env`, fill it in and test:

```bash
python src/smoke_test.py
python src/process_all.py
```

`process_all.py` calls Azure for every PDF once and caches the result. With `--offline` it uses only XML invoices and cached PDFs. Both variants overwrite the files in `results/`.

## 2. Azure Function

1. Create a Function App: **Flex Consumption, Python 3.12, 512 MB**.
2. Add the environment variables listed in `azure_function/local.settings.example.json` (without the first two).
3. In VS Code, right-click the `azure_function` folder and choose **Deploy to Function App**.
4. Use the `default` **host key** in the workflows. It works for both functions.

Replace the files in `azure_function/master` and the constant `OWN_VAT_ID` in `invoice_engine.py` with your company data.

## 3. Dataverse and Power App

Choose one:

- **Import the solution** from [`solution`](../solution). See its README for the connections and placeholders. The import of the sanitized file into another environment has not been tested.
- **Build it yourself** from the CSV files in `dataverse_import`. The wizard that creates a table from a file imports only the first 20 rows, so import the remaining rows afterwards. Check that every choice column contains all values.

## 4. Workflows

Follow [invoice-intake.md](../workflows/invoice-intake.md), [ar-daily-check.md](../workflows/ar-daily-check.md) and [audit-hook.md](../workflows/audit-hook.md). Keep AR Daily Check turned off until its test run looks right. Send reminders only to your own mailbox while testing.

## 5. Agent

1. Create an agent and paste [the instructions](../agent/finance-assistant-instructions.md).
2. Add the **Microsoft Dataverse MCP Server** and allow only `read_query`.
3. Add the audit workflow as a **Post tool use** hook.
4. Ask one test question, compare the numbers with the app, then publish to Teams.

## 6. Before real use

- Test with your own invoices and compare every field.
- Move the function key to Key Vault or use managed identity.
- Check data protection requirements and who may see which table.
