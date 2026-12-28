# Architecture

## Components

| Layer | Technology | Role |
|---|---|---|
| Entry | SharePoint library `Invoices` | A new file starts the process |
| Orchestration | Copilot Studio workflows | Call Azure, write data, approvals, alerts, reminders |
| Reading | Azure AI Document Intelligence, `prebuilt-invoice` | Fields from PDF and scanned invoices |
| Rules | Azure Functions, Python 3.12, Flex Consumption | Validation, risk score, reminders, bank matching |
| Classification | Azure OpenAI, `gpt-4.1-mini` | Suggests cost center and account, with a reason |
| Data | Microsoft Dataverse | 7 business tables and an audit log |
| User interface | Model-driven Power App | Lists, forms, charts and the Finance Overview dashboard |
| Chat | Copilot Studio agent in Teams | Read-only questions through the Dataverse MCP server |

XML invoices (Peppol UBL) are read directly by code, so they need no Document Intelligence.

## Design decisions

1. **Rules decide, AI assists.** An amount, a duplicate or a changed IBAN is a fact, so code checks it. AI is used where text must be understood.
2. **Supplier master data first.** For a known supplier the default cost center is used and AI only cross-checks it. A disagreement is shown to the approver.
3. **The Azure Function is stateless.** It returns JSON and the workflow writes to Dataverse. The same code can be tested on a laptop and reused with another front end.
4. **The agent can only read.** The only allowed MCP tool is `read_query`. This is a technical limit, not just an instruction.
5. **Exact table and column names are in the agent instructions.** The agent needs one or two queries and no schema lookup, which keeps the cost down.

## Tables

| Table | Main columns |
|---|---|
| Incoming Invoice | supplier, number, dates, net, VAT, total, IBAN, cost center, account, AI reason, issue codes, approval status |
| Invoice Finding | invoice, code, message, severity, status |
| Supplier | name, VAT ID, IBAN, default cost center and account, payment terms |
| Cost Center | name, code, approver, approval limit |
| Customer | name, payment terms, risk score, level and reason, open and overdue amount |
| Issued Invoice | number, customer, dates, amount, paid amount, status, reminder level |
| Bank Transaction | date, amount, counterparty, variable symbol, match result |
| Agent Audit Log | tool, query, result, user, conversation, time |

## Checks on an incoming invoice

| Code | Meaning | Severity | Result |
|---|---|---|---|
| `IBAN_CHANGED` | Bank account differs from the supplier record | critical | Blocked |
| `DUPLICATE` | Supplier and invoice number already received | critical | Blocked |
| `UNKNOWN_SUPPLIER` | Supplier is not in master data | high | Needs review |
| `WRONG_TOTAL` | Net plus VAT does not equal the total | high | Needs review |
| `WRONG_VAT_RATE` | Not a valid Slovak VAT rate | high | Needs review |
| `WRONG_CUSTOMER` | Invoice is addressed to another company | high | Needs review |
| `IBAN_INVALID` | IBAN checksum is wrong | high | Needs review |
| `INVALID_VAT_ID` | VAT ID is invalid or differs from the supplier record | medium | Needs review |
| `VAT_CALC_MISMATCH` | VAT does not match the rate | medium | Needs review |
| `LINE_MATH_ERROR` | Line items do not add up | medium | Needs review |
| `DUE_BEFORE_ISSUE` | Due date is before the issue date | medium | Needs review |

## Receivables

- **Risk score, 0 to 100:** average delay, share of payments more than 7 days late, recent trend and the oldest overdue invoice. 50 or more is high, 25 to 49 medium. Customers with fewer than 3 paid invoices are marked as new.
- **Reminders:** friendly (up to 14 days overdue), second (15 to 30 days), final notice (over 30 days). Each level is sent only once.
- **Bank matching:** by variable symbol. Payments are applied before reminders are created, so a customer who has just paid gets no reminder.
