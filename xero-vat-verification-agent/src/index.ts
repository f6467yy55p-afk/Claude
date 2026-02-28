import { loadConfig } from "./config.js";
import { runVatVerification } from "./agent.js";
import { formatReport } from "./report.js";

/**
 * Derive the period end date from CLI args or default to the end of the most
 * recently completed calendar quarter.
 */
function resolvePeriodEnd(): string {
  const arg = process.argv[2];
  if (arg) {
    // Validate format: YYYY-MM-DD
    if (!/^\d{4}-\d{2}-\d{2}$/.test(arg)) {
      console.error(
        `Error: period end date must be in YYYY-MM-DD format (got "${arg}")`
      );
      process.exit(1);
    }
    return arg;
  }

  // Auto-detect: end of the most recently completed quarter
  const now = new Date();
  const month = now.getMonth(); // 0-indexed
  const year = now.getFullYear();

  // Quarter end months: March (2), June (5), September (8), December (11)
  const quarterEndMonths = [2, 5, 8, 11];
  const lastEndMonth = quarterEndMonths.filter((m) => m < month).pop() ?? 11;
  const endYear = lastEndMonth === 11 && month === 11 ? year : lastEndMonth >= month ? year - 1 : year;

  // Last day of that month
  const endDate = new Date(endYear, lastEndMonth + 1, 0);
  return endDate.toISOString().split("T")[0];
}

async function main(): Promise<void> {
  const periodEnd = resolvePeriodEnd();

  let config;
  try {
    config = loadConfig();
  } catch (err) {
    console.error(`Configuration error: ${(err as Error).message}`);
    console.error(
      "\nCopy .env.example to .env and fill in your credentials, then retry."
    );
    process.exit(1);
  }

  console.log(`\nStarting VAT verification for period ending ${periodEnd}...`);
  console.log("Connecting to Xero via MCP server...\n");

  let report;
  try {
    report = await runVatVerification(config, periodEnd, (msg) => {
      process.stdout.write(`  ${msg}\n`);
    });
  } catch (err) {
    console.error(`\nVerification failed: ${(err as Error).message}`);
    process.exit(1);
  }

  // Print formatted report to stdout
  process.stdout.write(formatReport(report));

  // Also write raw JSON to a file for further processing
  const outputFile = `vat-report-${periodEnd}.json`;
  const { writeFile } = await import("fs/promises");
  await writeFile(outputFile, JSON.stringify(report, null, 2), "utf-8");
  console.log(`Raw JSON report saved to: ${outputFile}\n`);

  // Exit with non-zero code if the return is not ready to file
  if (report.overall_status === "do_not_file") {
    process.exit(2);
  }
}

main().catch((err) => {
  console.error("Unexpected error:", err);
  process.exit(1);
});
