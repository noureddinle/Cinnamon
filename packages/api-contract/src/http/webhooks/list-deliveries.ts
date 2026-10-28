import * as z from "zod";
import { webhookDeliverySchema, webhookDeliveryStatusSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { webhookPathSchema } from "./update-webhook.js";

export const listWebhookDeliveriesQuerySchema = cursorPaginationQuerySchema.extend({
  status: webhookDeliveryStatusSchema.optional(),
  eventType: z.string().trim().min(1).max(150).optional(),
});
export const listWebhookDeliveriesContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/webhooks/:webhookId/deliveries",
  auth: "workspace",
  params: webhookPathSchema,
  query: listWebhookDeliveriesQuerySchema,
  response: cursorPageSchema(webhookDeliverySchema),
});
