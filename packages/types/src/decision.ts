import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const decisionStatusSchema = z.enum(["active", "superseded", "retracted"]);
export type DecisionStatus = z.infer<typeof decisionStatusSchema>;

export const decisionSchema = z.object({
  id: uuidSchema,
  meetingAnalysisId: uuidSchema,
  decision: z.string().trim().min(1),
  rationale: z.string().nullable(),
  ownerUserId: uuidSchema.nullable(),
  ownerName: z.string().max(255).nullable(),
  sourceSegmentIds: z.array(z.number().int().nonnegative()),
  status: decisionStatusSchema,
  createdAt: timestampSchema,
});

export type Decision = z.infer<typeof decisionSchema>;
