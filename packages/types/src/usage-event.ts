import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { jsonObjectSchema } from "./json.js";
import { nonNegativeDecimalStringSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const usageEventSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  userId: uuidSchema.nullable(),
  meetingId: uuidSchema.nullable(),
  eventType: z.string().trim().min(1).max(100),
  quantity: nonNegativeDecimalStringSchema,
  unit: z.string().trim().min(1).max(50),
  idempotencyKey: z.string().max(255).nullable(),
  metadata: jsonObjectSchema,
  occurredAt: timestampSchema,
  createdAt: timestampSchema,
});

export type UsageEvent = z.infer<typeof usageEventSchema>;
