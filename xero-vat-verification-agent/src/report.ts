import { VatReport, CheckResult, Anomaly } from "./types.js";

const RESET = "\x1b[0m";
const BOLD = "\x1b[1m";
const GREEN = "\x1b[32m";
const YELLOW = "\x1b[33m";
const RED = "\x1b[31m";
const CYAN = "\x1b[36m";
const DIM = "\x1b[2m";

function colorForStatus(status: "pass" | "warning" | "fail"): string {
  if (status === "pass") return GREEN;
  if (status === "warning") return YELLOW;
  return RED;
}

function iconForStatus(status: "pass" | "warning" | "fail"): string {
  if (status === "pass") return "✓";
  if (status === "warning") return "⚠";
  return "✗";
}

function formatCurrency(amount: number, currency: string): string {
  return new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

function hr(): string {
  return DIM + "─".repeat(60) + RESET;
}

function formatCheck(check: CheckResult, currency: string): string {
  const color = colorForStatus(check.status);
  const icon = iconForStatus(check.status);
  const lines: string[] = [];

  lines.push(
    `  ${color}${BOLD}${icon} ${check.name}${RESET}  ${color}[${check.status.toUpperCase()}]${RESET}`
  );
  lines.push(`    ${check.message}`);

  if (check.details) {
    lines.push(`    ${DIM}${check.details}${RESET}`);
  }

  if (check.amount_discrepancy !== undefined && check.amount_discrepancy !== 0) {
    lines.push(
      `    ${YELLOW}Discrepancy: ${formatCurrency(check.amount_discrepancy, currency)}${RESET}`
    );
  }

  return lines.join("\n");
}

function formatAnomaly(anomaly: Anomaly, currency: string): string {
  return [
    `  ${YELLOW}⚠ ${anomaly.invoice_number}${RESET}`,
    `    ${anomaly.description}`,
    `    ${DIM}Amount: ${formatCurrency(anomaly.amount, currency)}${RESET}`,
  ].join("\n");
}

function overallStatusDisplay(
  status: "ready_to_file" | "review_needed" | "do_not_file"
): string {
  if (status === "ready_to_file") {
    return `${GREEN}${BOLD}✓ READY TO FILE${RESET}`;
  }
  if (status === "review_needed") {
    return `${YELLOW}${BOLD}⚠ REVIEW NEEDED${RESET}`;
  }
  return `${RED}${BOLD}✗ DO NOT FILE${RESET}`;
}

export function formatReport(report: VatReport): string {
  const { currency } = report;
  const lines: string[] = [];

  // Header
  lines.push("");
  lines.push(hr());
  lines.push(
    `${BOLD}${CYAN}  VAT Verification Report${RESET}`
  );
  lines.push(hr());
  lines.push(`  Organisation: ${BOLD}${report.organisation_name}${RESET}`);
  lines.push(
    `  Period:       ${report.period_start}  →  ${report.period_end}`
  );
  lines.push(`  Currency:     ${currency}`);
  lines.push("");

  // Summary
  lines.push(`${BOLD}  Summary${RESET}`);
  lines.push(hr());
  lines.push(
    `  Output VAT (sales):       ${formatCurrency(report.summary.output_vat_total, currency)}`
  );
  lines.push(
    `  Input VAT (purchases):   ${formatCurrency(report.summary.input_vat_total, currency)}`
  );
  lines.push(
    `  Net VAT liability:        ${BOLD}${formatCurrency(report.summary.net_vat_liability, currency)}${RESET}`
  );
  lines.push(
    `  Control account balance:  ${formatCurrency(report.summary.control_account_balance, currency)}`
  );

  const discColor =
    report.summary.discrepancy === 0
      ? GREEN
      : report.summary.discrepancy < 1
      ? YELLOW
      : RED;
  lines.push(
    `  Discrepancy:              ${discColor}${formatCurrency(report.summary.discrepancy, currency)}${RESET}`
  );
  lines.push("");

  // Checks
  lines.push(`${BOLD}  Verification Checks${RESET}`);
  lines.push(hr());
  for (const check of report.checks) {
    lines.push(formatCheck(check, currency));
    lines.push("");
  }

  // Anomalies
  if (report.anomalies && report.anomalies.length > 0) {
    lines.push(`${BOLD}  Anomalies Detected${RESET}`);
    lines.push(hr());
    for (const anomaly of report.anomalies) {
      lines.push(formatAnomaly(anomaly, currency));
      lines.push("");
    }
  }

  // Overall status
  lines.push(hr());
  lines.push(`  Status:  ${overallStatusDisplay(report.overall_status)}`);
  lines.push("");
  lines.push(`  ${BOLD}Recommendation${RESET}`);
  lines.push(`  ${report.recommendation}`);
  lines.push("");
  lines.push(hr());
  lines.push("");

  return lines.join("\n");
}
