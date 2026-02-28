import { z } from "zod";

export const CheckResultSchema = z.object({
  name: z.string(),
  status: z.enum(["pass", "warning", "fail"]),
  message: z.string(),
  details: z.string().optional(),
  amount_discrepancy: z.number().optional(),
});

export const AnomalySchema = z.object({
  invoice_number: z.string(),
  description: z.string(),
  amount: z.number(),
});

export const VatReportSchema = z.object({
  organisation_name: z.string(),
  period_start: z.string(),
  period_end: z.string(),
  currency: z.string(),

  summary: z.object({
    output_vat_total: z.number(),
    input_vat_total: z.number(),
    net_vat_liability: z.number(),
    control_account_balance: z.number(),
    discrepancy: z.number(),
  }),

  checks: z.array(CheckResultSchema),

  overall_status: z.enum(["ready_to_file", "review_needed", "do_not_file"]),
  recommendation: z.string(),

  anomalies: z.array(AnomalySchema).optional(),
});

export type CheckResult = z.infer<typeof CheckResultSchema>;
export type Anomaly = z.infer<typeof AnomalySchema>;
export type VatReport = z.infer<typeof VatReportSchema>;
