import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const meetingAnalysisSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  transcriptVersionId: uuidSchema,
  aiRunId: uuidSchema.nullable(),
  version: z.number().int().positive(),
  generatedTitle: z.string().max(500).nullable(),
  summaryOverview: z.string().trim().min(1),
  summaryKeyPoints: z.array(z.string()),
  sourceSegmentIds: z.array(z.number().int().nonnegative()),
  isCurrent: z.boolean(),
  generatedAt: timestampSchema,
  createdAt: timestampSchema,
});

export type MeetingAnalysis = z.infer<typeof meetingAnalysisSchema>;
