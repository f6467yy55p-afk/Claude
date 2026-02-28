import { query } from "@anthropic-ai/claude-agent-sdk";
import type { SDKMessage } from "@anthropic-ai/claude-agent-sdk";
import { Config } from "./config.js";
import { buildSystemPrompt, buildUserPrompt } from "./prompt.js";
import { VatReport, VatReportSchema } from "./types.js";

export type ProgressCallback = (message: string) => void;

// Read-only Xero MCP tools that the agent is permitted to call
const ALLOWED_XERO_TOOLS = [
  "mcp__xero__list-organisation-details",
  "mcp__xero__list-tax-rates",
  "mcp__xero__list-accounts",
  "mcp__xero__list-trial-balance",
  "mcp__xero__list-invoices",
  "mcp__xero__list-credit-notes",
  "mcp__xero__list-payments",
  "mcp__xero__list-bank-transactions",
];

export async function runVatVerification(
  config: Config,
  periodEnd: string,
  onProgress?: ProgressCallback
): Promise<VatReport> {
  const systemPrompt = buildSystemPrompt();
  const userPrompt = buildUserPrompt(periodEnd);

  // Build Xero environment from config
  const xeroEnv: Record<string, string> = {};
  if (config.xeroClientId) xeroEnv["XERO_CLIENT_ID"] = config.xeroClientId;
  if (config.xeroClientSecret)
    xeroEnv["XERO_CLIENT_SECRET"] = config.xeroClientSecret;
  if (config.xeroClientBearerToken)
    xeroEnv["XERO_CLIENT_BEARER_TOKEN"] = config.xeroClientBearerToken;

  let finalResult = "";

  const agentQuery = query({
    prompt: userPrompt,
    options: {
      systemPrompt,
      // Disable all built-in Claude Code tools — only Xero MCP tools are available
      tools: [],
      allowedTools: ALLOWED_XERO_TOOLS,
      mcpServers: {
        xero: {
          type: "stdio",
          command: "npx",
          args: ["-y", "@xeroapi/xero-mcp-server@latest"],
          env: xeroEnv,
        },
      },
      maxTurns: 15,
      maxBudgetUsd: 1.0,
      persistSession: false,
    },
  });

  for await (const message of agentQuery as AsyncIterable<SDKMessage>) {
    if (message.type === "system" && (message as any).subtype === "init") {
      const initMsg = message as any;
      const failedServers = (initMsg.mcp_servers ?? []).filter(
        (s: any) => s.status !== "connected"
      );
      if (failedServers.length > 0) {
        throw new Error(
          `Failed to connect to Xero MCP server: ${failedServers
            .map((s: any) => s.name)
            .join(", ")}`
        );
      }
      onProgress?.("Connected to Xero MCP server");
    }

    if (message.type === "assistant") {
      const assistantMsg = message as any;
      for (const block of assistantMsg.content ?? []) {
        if (block.type === "tool_use") {
          const toolName = (block.name as string).replace("mcp__xero__", "");
          onProgress?.(`Fetching: ${toolName}`);
        }
      }
    }

    if (message.type === "result") {
      const resultMsg = message as any;
      if (resultMsg.subtype === "success") {
        finalResult = resultMsg.result ?? "";
      } else {
        const errorDetails = resultMsg.errors?.join(", ") ?? resultMsg.subtype;
        throw new Error(`Agent failed (${resultMsg.subtype}): ${errorDetails}`);
      }
    }
  }

  return parseReport(finalResult);
}

function parseReport(text: string): VatReport {
  // Extract JSON from the response — agent may wrap it in markdown code fences
  const fenceMatch = text.match(/```(?:json)?\s*([\s\S]*?)\s*```/);
  const jsonString = fenceMatch ? fenceMatch[1] : text.match(/(\{[\s\S]*\})/)?.[1] ?? text;

  let parsed: unknown;
  try {
    parsed = JSON.parse(jsonString.trim());
  } catch {
    throw new Error(
      `Agent response is not valid JSON.\n\nRaw response:\n${text}`
    );
  }

  const result = VatReportSchema.safeParse(parsed);
  if (!result.success) {
    throw new Error(
      `Agent response does not match expected schema: ${result.error.message}\n\nParsed value:\n${JSON.stringify(parsed, null, 2)}`
    );
  }

  return result.data;
}
