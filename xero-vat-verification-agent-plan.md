# Xero VAT Verification Agent — Implementation Plan

## Overview

An AI agent built with the Claude Agent SDK (TypeScript) that connects to Xero accounting software via the official Xero MCP server to verify the VAT control account before filing a VAT return.

---

## Architecture

```
┌──────────────────────┐       stdio        ┌────────────────────┐      HTTPS      ┌───────┐
│  VAT Verification    │ ◄────────────────► │  Xero MCP Server   │ ◄─────────────► │  Xero │
│  Agent (Agent SDK)   │   MCP protocol     │  (@xeroapi/...)    │   OAuth2 API    │  API  │
└──────────────────────┘                    └────────────────────┘                 └───────┘
```

- **Claude Agent SDK** orchestrates the AI agent, sending a structured prompt and receiving a structured JSON report.
- **Xero MCP Server** (`@xeroapi/xero-mcp-server`) is launched as a child process via stdio, providing read-only access to Xero's accounting data through the Model Context Protocol.
- **Xero API** is accessed by the MCP server using OAuth2 credentials.

---

## Project Structure

```
xero-vat-verification-agent/
├── package.json
├── tsconfig.json
├── .env.example          # Template for Xero/Anthropic credentials
├── .gitignore
├── src/
│   ├── index.ts          # Entry point — runs agent, streams progress, outputs report
│   ├── agent.ts          # Agent SDK query config with Xero MCP server connection
│   ├── prompt.ts         # System prompt with verification procedure instructions
│   ├── types.ts          # Zod schemas for structured VAT report output
│   ├── report.ts         # Formats JSON report for human-readable console output
│   └── config.ts         # Loads and validates credentials from .env
└── tests/
    ├── report.test.ts    # Unit tests for report formatting
    └── prompt.test.ts    # Snapshot tests for prompt construction
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `@anthropic-ai/claude-agent-sdk` | Orchestrates the AI agent with tool access and structured output |
| `dotenv` | Loads environment variables from `.env` |
| `zod` | Defines and validates the structured report schema |
| `@xeroapi/xero-mcp-server` (dev) | Xero MCP server, launched as a subprocess |
| `tsx` (dev) | Runs TypeScript directly |
| `vitest` (dev) | Test runner |

---

## How the Agent Connects to Xero

The Agent SDK's `mcpServers` option launches the Xero MCP server as a subprocess using stdio transport:

```typescript
mcpServers: {
  xero: {
    type: "stdio",
    command: "npx",
    args: ["-y", "@xeroapi/xero-mcp-server@latest"],
    env: {
      XERO_CLIENT_ID: config.xeroClientId,
      XERO_CLIENT_SECRET: config.xeroClientSecret,
    },
  },
}
```

The agent is restricted to read-only Xero MCP tools via an `allowedTools` whitelist — no filesystem or other access is granted.

---

## Xero Data Fetched via MCP

| Step | MCP Tool | Purpose |
|------|----------|---------|
| 1 | `list-organisation-details` | Confirm org name, country, currency, VAT scheme |
| 2 | `list-tax-rates` | Get all configured VAT rates (standard, reduced, zero, exempt) |
| 3 | `list-accounts` | Identify the VAT control account(s) |
| 4 | `list-trial-balance` | Get current VAT control account balance |
| 5 | `list-invoices` (sales) | Sum output VAT on sales invoices for the period |
| 6 | `list-invoices` (purchases) | Sum input VAT on purchase invoices for the period |
| 7 | `list-credit-notes` | Account for credit notes affecting VAT |
| 8 | `list-payments` | Check for VAT payments already made to HMRC |
| 9 | `list-bank-transactions` | Find direct bank entries with VAT implications |

---

## Verification Checks

### Check 1 — VAT Collected vs VAT Paid Reconciliation

- Sum all output VAT (from sales invoices and credit notes received) for the period.
- Sum all input VAT (from purchase invoices and credit notes issued) for the period.
- Compute **net VAT liability** = output VAT − input VAT.

### Check 2 — Control Account Balance Agreement

- Compare the computed net VAT liability to the trial balance figure for the VAT control account.
- Flag any discrepancy with the amount and possible causes.

### Check 3 — Tax Rate Consistency

- Verify all invoices use valid, configured tax rates from the organisation's Xero setup.
- Flag invoices using unexpected or custom tax rates.

### Check 4 — Anomaly Detection

- Detect unusually large individual VAT amounts (outliers above 2 standard deviations).
- Flag negative VAT on sales or positive VAT on purchases (reversed polarity).
- Identify invoices with 0% VAT applied to typically standard-rated categories.
- Check for duplicate invoice numbers.

### Check 5 — Period Completeness

- Verify no draft or unapproved invoices exist for the period that should be included.
- Check the period's date range for gaps in invoice numbering (if sequential).

### Check 6 — Prior Period Comparison

- Compare this period's VAT figures to the previous period.
- Flag variations greater than 25% with an explanation request.

---

## Structured Output

The agent returns a JSON report conforming to a Zod schema with the following structure:

```
{
  organisation_name: string
  period_start: string
  period_end: string
  currency: string

  summary: {
    output_vat_total: number
    input_vat_total: number
    net_vat_liability: number
    control_account_balance: number
    discrepancy: number
  }

  checks: [
    {
      name: string
      status: "pass" | "warning" | "fail"
      message: string
      details?: string
      amount_discrepancy?: number
    }
  ]

  overall_status: "ready_to_file" | "review_needed" | "do_not_file"
  recommendation: string

  anomalies?: [
    {
      invoice_number: string
      description: string
      amount: number
    }
  ]
}
```

### Overall Status Logic

| Status | Condition |
|--------|-----------|
| `ready_to_file` | All checks pass |
| `review_needed` | Warnings present but no failures |
| `do_not_file` | One or more checks failed |

---

## Configuration

The agent requires the following environment variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `XERO_CLIENT_ID` | Yes* | Xero OAuth2 app client ID |
| `XERO_CLIENT_SECRET` | Yes* | Xero OAuth2 app client secret |
| `XERO_CLIENT_BEARER_TOKEN` | Alt* | Pre-obtained bearer token (alternative to ID/secret) |
| `ANTHROPIC_API_KEY` | Yes | Claude API key (read automatically by Agent SDK) |

*Either `CLIENT_ID` + `CLIENT_SECRET` or `BEARER_TOKEN` must be provided.

---

## Implementation Sequence

1. Initialise project — `package.json`, `tsconfig.json`, `.gitignore`, `.env.example`
2. Implement `src/config.ts` and `src/types.ts` (no cross-dependencies)
3. Implement `src/prompt.ts` (system and user prompts)
4. Implement `src/agent.ts` (Agent SDK integration with Xero MCP)
5. Implement `src/report.ts` (console output formatting)
6. Implement `src/index.ts` (entry point wiring)
7. Add unit tests
8. End-to-end testing with a Xero sandbox/demo organisation

---

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| **Pagination** — `list-invoices` may not return all invoices at once | Prompt instructs the agent to check for pagination and make follow-up calls |
| **Token budget** — large invoice volumes could be expensive | Use Sonnet model with `maxTurns: 15` and `maxBudgetUsd: 1.00`; agent summarises rather than enumerates |
| **No journal-level access** — Xero MCP server doesn't expose manual journals | Agent notes this limitation and recommends manual review if unexplained differences exist |
| **OAuth token expiry** — bearer tokens have limited lifetimes | Config supports both OAuth2 client credentials flow and pre-obtained tokens |

---

## Usage

```bash
# Install dependencies
npm install

# Configure credentials
cp .env.example .env
# Edit .env with your Xero and Anthropic credentials

# Run verification for a specific period
npm start -- 2025-03-31

# Run verification for most recent quarter (auto-detected)
npm start
```
