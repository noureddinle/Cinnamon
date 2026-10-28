import * as z from "zod";
import { uuidSchema, webhookEndpointStatusSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { publicWebhookEndpointSchema } from "./list-webhooks.js";

export const webhookPathSchema = z.object({ workspaceId: uuidSchema, webhookId: uuidSchema });
export const updateWebhookBodySchema = z.object({
  url: z.url({ protocol: /^https$/ }).optional(),
  subscribedEvents: z.array(z.string().trim().min(1).max(150)).min(1).optional(),
  status: webhookEndpointStatusSchema.optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });
export const updateWebhookContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/webhooks/:webhookId",
  auth: "workspace",
  params: webhookPathSchema,
  requestFormat: "json",
  body: updateWebhookBodySchema,
  response: publicWebhookEndpointSchema,
});
