# Security

| Risk | What this project does | What production needs |
|---|---|---|
| Changed bank account on an invoice | Compares with the supplier record, blocks, tells people to call a known number | A second person approves every change of supplier master data |
| AI invents or changes data | Rules are in code, the agent has only `read_query` | Regular checks of agent answers |
| Payment without approval | The project cannot pay anything | Keep payments in the bank or ERP with their own approval |
| Nobody knows what the agent read | Every query is written to an audit log with user and time | Retention period and restricted access to the log |
| Leaked keys | `.env` is ignored by Git, the published solution has placeholders | Key Vault or managed identity, regular key rotation |
| Reminders sent to the wrong people | Demo e-mails go only to an internal mailbox | Approval before the first real mailing |

The agent uses the signed-in user's account, so Dataverse permissions apply to every question.

The audit log stores up to 3,900 characters of each query and result, so it contains financial data itself. Restrict who can read it.

If the audit workflow fails, the agent still answers (failure mode *Continue*). Use *Stop* if a complete log is mandatory.
