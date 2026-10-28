import * as z from "zod";
import { jsonObjectSchema, timestampSchema, uuidSchema } from "@software/types";

export const webhookEventEnvelopeSchema = z.object({
  schemaVersion: z.literal(1),
  eventId: uuidSchema,
  type: z.string().trim().min(1).max(150),
  workspaceId: uuidSchema,
  occurredAt: timestampSchema,
  data: jsonObjectSchema,
});
export type WebhookEventEnvelope = z.infer<typeof webhookEventEnvelopeSchema>;
