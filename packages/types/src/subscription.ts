import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const subscriptionStatusSchema = z.enum([
  "trialing",
  "active",
  "past_due",
  "paused",
  "cancelled",
  "expired",
]);
export type SubscriptionStatus = z.infer<typeof subscriptionStatusSchema>;

export const subscriptionSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  provider: z.string().trim().min(1).max(30),
  providerCustomerId: z.string().max(255).nullable(),
  providerSubscriptionId: z.string().max(255).nullable(),
  planCode: z.string().trim().min(1).max(50),
  status: subscriptionStatusSchema,
  currentPeriodStart: timestampSchema.nullable(),
  currentPeriodEnd: timestampSchema.nullable(),
  cancelAtPeriodEnd: z.boolean(),
  cancelledAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
});

export type Subscription = z.infer<typeof subscriptionSchema>;
