import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { sha256HexSchema } from "./hash.js";
import { uuidSchema } from "./uuid.js";

export const webhookEndpointStatusSchema = z.enum(["active", "disabled"]);
export type WebhookEndpointStatus = z.infer<typeof webhookEndpointStatusSchema>;

export const webhookEndpointSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  createdByUserId: uuidSchema.nullable(),
  url: z.url({ protocol: /^https$/ }),
  secretHash: sha256HexSchema,
  subscribedEvents: z.array(z.string()),
  status: webhookEndpointStatusSchema,
  failureCount: z.number().int().nonnegative(),
  lastSuccessAt: timestampSchema.nullable(),
  lastFailureAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type WebhookEndpoint = z.infer<typeof webhookEndpointSchema>;
