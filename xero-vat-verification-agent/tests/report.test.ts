import { describe, it, expect } from "vitest";
import { formatReport } from "../src/report.js";
import { VatReport } from "../src/types.js";

const BASE_REPORT: VatReport = {
  organisation_name: "Acme Ltd",
  period_start: "2025-01-01",
  period_end: "2025-03-31",
  currency: "GBP",
  summary: {
    output_vat_total: 10000,
    input_vat_total: 4000,
    net_vat_liability: 6000,
    control_account_balance: 6000,
    discrepancy: 0,
  },
  checks: [
    {
      name: "VAT Reconciliation",
      status: "pass",
      message: "Output minus input VAT matches net liability.",
    },
    {
      name: "Control Account Agreement",
      status: "pass",
      message: "Trial balance agrees with computed net liability.",
    },
  ],
  overall_status: "ready_to_file",
  recommendation: "All checks passed. The VAT return is ready to file.",
};

describe("formatReport", () => {
  it("includes the organisation name", () => {
    const output = formatReport(BASE_REPORT);
    expect(output).toContain("Acme Ltd");
  });

  it("includes the period dates", () => {
    const output = formatReport(BASE_REPORT);
    expect(output).toContain("2025-01-01");
    expect(output).toContain("2025-03-31");
  });

  it("formats currency amounts", () => {
    const output = formatReport(BASE_REPORT);
    // Net VAT liability of £6,000.00
    expect(output).toContain("6,000.00");
  });

  it("shows READY TO FILE for ready_to_file status", () => {
    const output = formatReport(BASE_REPORT);
    expect(output).toContain("READY TO FILE");
  });

  it("shows REVIEW NEEDED for review_needed status", () => {
    const report: VatReport = {
      ...BASE_REPORT,
      overall_status: "review_needed",
      checks: [
        {
          name: "Prior Period Comparison",
          status: "warning",
          message: "Output VAT increased by 40% compared to prior quarter.",
          details: "Previous period output VAT: £7,143. This period: £10,000.",
        },
      ],
      recommendation: "Review the 40% increase in output VAT before filing.",
    };
    const output = formatReport(report);
    expect(output).toContain("REVIEW NEEDED");
  });

  it("shows DO NOT FILE for do_not_file status", () => {
    const report: VatReport = {
      ...BASE_REPORT,
      overall_status: "do_not_file",
      checks: [
        {
          name: "Control Account Agreement",
          status: "fail",
          message: "Trial balance does not match computed net liability.",
          amount_discrepancy: 500,
        },
      ],
      recommendation: "Investigate the £500 discrepancy before filing.",
    };
    const output = formatReport(report);
    expect(output).toContain("DO NOT FILE");
  });

  it("shows discrepancy amount when present", () => {
    const report: VatReport = {
      ...BASE_REPORT,
      checks: [
        {
          name: "Control Account Agreement",
          status: "fail",
          message: "Discrepancy found.",
          amount_discrepancy: 123.45,
        },
      ],
      overall_status: "do_not_file",
      recommendation: "Investigate.",
    };
    const output = formatReport(report);
    expect(output).toContain("123.45");
  });

  it("includes anomaly section when anomalies are present", () => {
    const report: VatReport = {
      ...BASE_REPORT,
      anomalies: [
        {
          invoice_number: "INV-9999",
          description: "Unusually large VAT amount — 3.2 standard deviations above mean.",
          amount: 4500,
        },
      ],
    };
    const output = formatReport(report);
    expect(output).toContain("INV-9999");
    expect(output).toContain("Anomalies Detected");
    expect(output).toContain("4,500.00");
  });

  it("omits anomaly section when no anomalies", () => {
    const output = formatReport(BASE_REPORT);
    expect(output).not.toContain("Anomalies Detected");
  });

  it("includes all check names", () => {
    const output = formatReport(BASE_REPORT);
    expect(output).toContain("VAT Reconciliation");
    expect(output).toContain("Control Account Agreement");
  });

  it("shows check details when present", () => {
    const report: VatReport = {
      ...BASE_REPORT,
      checks: [
        {
          name: "Tax Rate Consistency",
          status: "warning",
          message: "Two invoices use unexpected tax rates.",
          details: "INV-101 uses 17.5% (legacy rate); INV-202 uses 0% on standard-rated supply.",
        },
      ],
    };
    const output = formatReport(report);
    expect(output).toContain("INV-101 uses 17.5%");
  });
});
