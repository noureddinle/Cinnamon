import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const aiJobExecutionStatusSchema = z.enum([
  "running",
  "retryable",
  "completed",
  "failed",
]);
export type AiJobExecutionStatus = z.infer<typeof aiJobExecutionStatusSchema>;

export const aiJobExecutionSchema = z.object({
  jobId: uuidSchema,
  jobType: z.string().trim().min(1).max(100),
  workspaceId: uuidSchema,
  meetingId: uuidSchema.nullable(),
  status: aiJobExecutionStatusSchema,
  attemptCount: z.number().int().nonnegative(),
  pubsubMessageId: z.string().nullable(),
  resultUri: z.string().nullable(),
  leaseExpiresAt: timestampSchema.nullable(),
  lastErrorCode: z.string().max(255).nullable(),
  lastErrorMessage: z.string().nullable(),
  startedAt: timestampSchema.nullable(),
  completedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
});

export type AiJobExecution = z.infer<typeof aiJobExecutionSchema>;
