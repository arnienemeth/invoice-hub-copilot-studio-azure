# Cost

## Measured in this project

| Action | Copilot Credits | USD at 0.01 per credit |
|---|---|---|
| One incoming invoice, whole workflow | 1.3 to 1.4 | 0.014 |
| Daily receivables check with 8 reminders | 6.63 | 0.066 |
| Agent: "Which invoices are blocked and why?" | 21.73 | 0.217 |
| Agent: overdue customers and their risk | 12.14 | 0.121 |
| Agent: refused approval and reminder draft | 14.38 | 0.144 |

The agent figures come from single questions in the Copilot Studio preview. Your numbers will differ with the length of the question, the data and the model.

![Credits per question](../screenshots/agent-credits-per-question.png)

## What a company would pay

Assumptions: 75 % PDF invoices with one page, 60 agent questions, 22 daily checks, 2 app users, January 2027 list prices, EUR 0.9365 for USD 1.

| Invoices per month | Total EUR per month | EUR per invoice |
|---|---|---|
| 50 | 53.21 | 1.06 |
| 200 | 55.22 | 0.28 |
| 500 | 59.22 | 0.12 |
| 1,000 | 72.92 | 0.07 |
| 2,000 | 93.29 | 0.05 |

Not included: Microsoft 365 licences, Dataverse storage, tax, implementation and support.

## Who needs which licence, and why

| Who | Licence | Why | EUR per person a month |
|---|---|---|---|
| Approves invoices or asks the agent in Teams: managers, sales, purchasing | Microsoft 365 with Teams | Approvals and the agent work in Teams | from 6.56, usually already paid |
| Works in the app: accountant, finance manager | + Power Apps Premium | They open the app to search, check and correct all invoice and customer records | 20.60 |
| Changes and maintains the agent: one IT person or a partner | + Copilot Studio author role or user licence | Needed to open and edit the agent and the workflows | 0 |

**Copilot Studio is not free.** The author role costs nothing, but the company needs a paid plan: pay-as-you-go through Azure (USD 0.01 per credit) or a prepaid pack (USD 250 a month for 25,000 credits). Testing changes uses credits too and is not included in the table below. A maintainer who also changes the app needs Power Apps Premium.

This agent uses the GitHub Copilot harness, where users with a Microsoft 365 Copilot licence also consume credits.

Sources: [Copilot Studio licensing](https://learn.microsoft.com/microsoft-copilot-studio/requirements-licensing), [Copilot Studio licensing guidance](https://www.microsoft.com/licensing/guidance/microsoft-copilot-studio), [Microsoft 365 prices 2026](https://www.microsoft.com/en-us/licensing/news/2026-m365-packaging-pricing-updates).

**Confirm before a rollout:** the sources do not say clearly whether agent users may read custom Dataverse tables without a Power Apps licence. Ask a Microsoft partner.

## Cost for the whole company, EUR per month

| | 10 people | 50 people | 200 people |
|---|---|---|---|
| App users / questions / invoices | 2 / 60 / 200 | 5 / 300 / 500 | 10 / 1,200 / 1,500 |
| Power Apps licences | 41 | 103 | 206 |
| Copilot Studio, questions in Teams | 9 | 45 | 181 |
| Copilot Studio, workflows | 4 | 8 | 21 |
| Azure | 1 | 1 | 12 |
| **Added cost for Invoice Hub** | **55** | **157** | **420** |
| Per person | 5.52 | 3.14 | 2.10 |
| Microsoft 365 Business Basic, usually already paid | 66 | 328 | 1,311 |

Assumes 6 questions per person a month.

## What this means

- **Automation is cheap, licences and chat are not.** One agent question costs as much as processing about 11 invoices.
- **Power Automate Premium** (USD 15 a month) becomes cheaper than pay-as-you-go workflows at about 970 invoices a month. The workflows would have to be rebuilt there.
- **Prepaid credit packs** cost USD 250 for 25,000 credits from January 2027. That is the same price per credit as pay-as-you-go.

All inputs and price sources are in [InvoiceHub_cost_calculator.xlsx](InvoiceHub_cost_calculator.xlsx).
