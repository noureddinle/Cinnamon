import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { jsonObjectSchema } from "./json.js";
import { tokenCountSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const aiRunStatusSchema = z.enum([
  "running",
  "completed",
  "failed",
  "cancelled",
]);
export type AiRunStatus = z.infer<typeof aiRunStatusSchema>;

export const aiRunSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema.nullable(),
  requestedByUserId: uuidSchema.nullable(),
  taskType: z.string().trim().min(1).max(100),
  modelName: z.string().trim().min(1).max(255),
  status: aiRunStatusSchema,
  inputTokens: tokenCountSchema,
  outputTokens: tokenCountSchema,
  cachedInputTokens: tokenCountSchema,
  latencyMs: z.number().int().nonnegative().nullable(),
  requestId: z.string().max(255).nullable(),
  errorCode: z.string().max(255).nullable(),
  errorMessage: z.string().nullable(),
  metadata: jsonObjectSchema,
  startedAt: timestampSchema,
  completedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
});

export type AiRun = z.infer<typeof aiRunSchema>;
