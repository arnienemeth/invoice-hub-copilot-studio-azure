# Workflow: Audit Hook PostTool

A **Post tool use** hook of the Finance Assistant. After each query it adds one row to Agent Audit Log: tool, query, result, user, conversation and time. Long texts are cut to 3,900 characters.

![Audit log](../screenshots/agent-audit-log.png)

Hook settings: event *Post tool use*, tool *Microsoft Dataverse MCP Server*, failure mode *Continue*.

Known warning: `suppressOutput: expected type boolean, but the flow returned type string`. Copilot Studio ignores the value and the agent works normally.
