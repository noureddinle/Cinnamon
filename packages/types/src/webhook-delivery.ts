import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { jsonObjectSchema } from "./json.js";
import { uuidSchema } from "./uuid.js";

export const webhookDeliveryStatusSchema = z.enum([
  "pending",
  "delivering",
  "delivered",
  "failed",
  "dead",
]);
export type WebhookDeliveryStatus = z.infer<typeof webhookDeliveryStatusSchema>;

export const webhookDeliverySchema = z.object({
  id: uuidSchema,
  endpointId: uuidSchema,
  eventId: uuidSchema,
  eventType: z.string().trim().min(1).max(150),
  payload: jsonObjectSchema,
  status: webhookDeliveryStatusSchema,
  attemptCount: z.number().int().nonnegative(),
  responseStatus: z.number().int().min(100).max(599).nullable(),
  responseBody: z.string().nullable(),
  nextAttemptAt: timestampSchema.nullable(),
  deliveredAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
});

export type WebhookDelivery = z.infer<typeof webhookDeliverySchema>;
