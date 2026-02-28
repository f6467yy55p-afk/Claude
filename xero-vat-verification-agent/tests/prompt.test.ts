import { describe, it, expect } from "vitest";
import { buildSystemPrompt, buildUserPrompt } from "../src/prompt.js";

describe("buildSystemPrompt", () => {
  it("returns a non-empty string", () => {
    const prompt = buildSystemPrompt();
    expect(typeof prompt).toBe("string");
    expect(prompt.length).toBeGreaterThan(100);
  });

  it("mentions all required verification checks", () => {
    const prompt = buildSystemPrompt();
    expect(prompt).toContain("VAT Reconciliation");
    expect(prompt).toContain("Control Account Agreement");
    expect(prompt).toContain("Tax Rate Consistency");
    expect(prompt).toContain("Anomaly Detection");
    expect(prompt).toContain("Period Completeness");
    expect(prompt).toContain("Prior Period Comparison");
  });

  it("instructs the agent to handle pagination", () => {
    const prompt = buildSystemPrompt();
    expect(prompt.toLowerCase()).toContain("paginated");
  });

  it("describes all required MCP tools", () => {
    const prompt = buildSystemPrompt();
    expect(prompt).toContain("list-organisation-details");
    expect(prompt).toContain("list-tax-rates");
    expect(prompt).toContain("list-accounts");
    expect(prompt).toContain("list-trial-balance");
    expect(prompt).toContain("list-invoices");
    expect(prompt).toContain("list-credit-notes");
    expect(prompt).toContain("list-payments");
    expect(prompt).toContain("list-bank-transactions");
  });

  it("defines the three possible overall_status values", () => {
    const prompt = buildSystemPrompt();
    expect(prompt).toContain("ready_to_file");
    expect(prompt).toContain("review_needed");
    expect(prompt).toContain("do_not_file");
  });

  it("includes JSON schema for the output", () => {
    const prompt = buildSystemPrompt();
    expect(prompt).toContain("organisation_name");
    expect(prompt).toContain("period_start");
    expect(prompt).toContain("period_end");
    expect(prompt).toContain("net_vat_liability");
    expect(prompt).toContain("control_account_balance");
  });

  it("is stable across calls (snapshot behaviour)", () => {
    expect(buildSystemPrompt()).toBe(buildSystemPrompt());
  });
});

describe("buildUserPrompt", () => {
  it("includes the period end date", () => {
    const prompt = buildUserPrompt("2025-03-31");
    expect(prompt).toContain("2025-03-31");
  });

  it("derives a period start approximately 3 months before the end date", () => {
    const prompt = buildUserPrompt("2025-03-31");
    // Q1 2025: should start around 2025-01-01
    expect(prompt).toContain("2025-01-01");
  });

  it("handles Q2 end date", () => {
    const prompt = buildUserPrompt("2025-06-30");
    expect(prompt).toContain("2025-04-01");
  });

  it("handles Q3 end date", () => {
    const prompt = buildUserPrompt("2025-09-30");
    expect(prompt).toContain("2025-07-01");
  });

  it("handles Q4 end date", () => {
    const prompt = buildUserPrompt("2025-12-31");
    expect(prompt).toContain("2025-10-01");
  });

  it("instructs the agent to return structured JSON", () => {
    const prompt = buildUserPrompt("2025-03-31");
    expect(prompt.toLowerCase()).toContain("json");
  });
});
