# Invoice Hub: invoices and receivables with Copilot Studio, Power Platform and Azure

Invoice Hub reads incoming invoices, checks them, sends them for approval in Microsoft Teams, watches unpaid customer invoices and answers finance questions in chat. It is built for small and medium companies that already use Microsoft 365.

[![Watch the 3-minute demo](screenshots/demo-preview.png)](docs/invoice-hub-demo.mp4)

**[Watch the 3-minute demo](docs/invoice-hub-demo.mp4)** (English captions)

![Finance Overview dashboard](screenshots/power-app-dashboard.png)

## What it solves

| Problem in a small finance team | What Invoice Hub does |
|---|---|
| Invoices are typed in by hand | Reads PDF, scanned PDF and Peppol XML invoices |
| A fraudster sends an invoice with a changed bank account | Compares the IBAN with the supplier record, blocks the invoice and sends an alert |
| The same invoice is paid twice | Blocks a repeated supplier and invoice number |
| Approvals get lost in e-mail | Sends an approval request to Teams and stores the decision |
| Nobody follows up on late payers | Scores customer risk daily and prepares three levels of reminders |
| "Who owes us money?" needs a spreadsheet | An agent in Teams answers from live data |

## How it works

```mermaid
flowchart LR
    A[Invoice in SharePoint<br/>PDF, scan or XML] --> B[Workflow<br/>Invoice Intake]
    B --> C[Azure Function<br/>process-invoice]
    C --> D[Document Intelligence]
    C --> E[Azure OpenAI<br/>gpt-4.1-mini]
    B --> F[(Dataverse)]
    B -->|checks passed or need review| G[Approval in Teams]
    B -->|blocked| H[Alert in Teams]
    G --> F
    I[Workflow<br/>AR Daily Check] --> J[Azure Function<br/>ar-daily]
    I --> F
    I --> K[Reminders and<br/>daily summary]
    F --> L[Power App<br/>and dashboard]
    F --> M[Finance Assistant<br/>agent in Teams]
    M --> N[Audit log]
```

**Rules decide, AI assists.** Totals, VAT, IBAN, duplicates and overdue amounts are calculated by plain Python code. AI reads the document, suggests the cost center and answers questions. It never approves or pays anything. More in [docs/architecture.md](docs/architecture.md).

## Screenshots

| | |
|---|---|
| **Approval in Teams** with the AI explanation and the result of the checks<br/>![Approval](screenshots/teams-approval.png) | **Finance Assistant** explains the blocked invoices<br/>![Agent answer](screenshots/teams-agent-answer.png) |
| **Alert and daily summary** in Teams<br/>![Alert](screenshots/teams-alert-and-daily-summary.png) | **Overdue customers and findings**<br/>![Overdue](screenshots/power-app-overdue-and-findings.png) |

The Power App interface and data are in English. Teams and the Copilot Studio designer were used in Slovak, so some buttons are in Slovak.

## Test results

62 generated test invoices (41 PDF or scanned, 21 XML) with 11 planted problems:

| Measure | Result |
|---|---|
| Extracted fields correct | 372 of 372 |
| Planted problems found | 11 of 11, no false alarms |
| Cost center and account suggested by AI | 62 of 62 |

The invoices were generated for this project and their layouts are similar. **Expect lower accuracy on real invoices** and test with your own before relying on it. The full report is in [results/accuracy_report.md](results/accuracy_report.md).

## Cost

Measured in this project:

- one invoice: about **1.4 Copilot Credits** (USD 0.014)
- one question to the agent: **12 to 22 credits** (USD 0.12 to 0.22)

| Added cost a month | 10 people | 50 people | 200 people |
|---|---|---|---|
| EUR, January 2027 list prices | 55 | 157 | 420 |

People who approve or ask questions in Teams need Microsoft 365, not a Copilot Studio licence. App users also need Power Apps Premium. Microsoft 365 licences, Dataverse storage and tax are not included. Try your own numbers in the [cost calculator](docs/InvoiceHub_cost_calculator.xlsx). Licences, assumptions and the cost breakdown are in [docs/cost.md](docs/cost.md).

## Repository

| Folder | Content |
|---|---|
| [azure_function](azure_function) | Python functions `process-invoice` and `ar-daily`, validation and receivables engines |
| [workflows](workflows) | The three workflows, step by step, with the expressions used |
| [agent](agent) | Instructions and settings of the Finance Assistant |
| [solution](solution) | Sanitized Power Platform solution (tables, app, agent, workflows) |
| [data](data), [dataverse_import](dataverse_import) | Fictitious invoices, customers and bank transactions |
| [src](src), [tests](tests) | Batch processing scripts and unit tests |
| [docs](docs) | Architecture, setup, security, cost and lessons learned |

## Quick start

The business rules run without Azure:

```bash
pip install pytest
python -m pytest tests
```

To build the whole solution, follow [docs/setup-guide.md](docs/setup-guide.md).

## Known limitations

- Approvals go to one person. The approver by cost center and limit is calculated and shown, but not yet used for routing.
- Reminders are sent to an internal demo mailbox, never to customers.
- Function keys are stored in the workflow. Use Azure Key Vault or managed identity in production.
- There is no connection to an accounting system or a bank. Bank transactions are imported from a file.

## Disclaimer

This is a demonstration project. All companies, people, bank accounts and invoices are fictitious. It does not give accounting, tax or legal advice.

---

**Arnold Németh** · [GitHub](https://github.com/arnienemeth)
