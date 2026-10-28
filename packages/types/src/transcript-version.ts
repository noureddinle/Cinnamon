import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { secondsSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const transcriptVersionStatusSchema = z.enum([
  "processing",
  "completed",
  "failed",
]);
export type TranscriptVersionStatus = z.infer<typeof transcriptVersionStatusSchema>;

export const transcriptVersionSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  version: z.number().int().positive(),
  source: z.string().trim().min(1).max(30),
  modelName: z.string().max(255).nullable(),
  language: z.string().max(16).nullable(),
  durationSeconds: secondsSchema.nullable(),
  status: transcriptVersionStatusSchema,
  isCurrent: z.boolean(),
  createdByUserId: uuidSchema.nullable(),
  createdAt: timestampSchema,
});

export type TranscriptVersion = z.infer<typeof transcriptVersionSchema>;
