import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { publicWebhookEndpointSchema } from "./list-webhooks.js";

export const createWebhookBodySchema = z.object({
  url: z.url({ protocol: /^https$/ }),
  subscribedEvents: z.array(z.string().trim().min(1).max(150)).min(1),
});
export const createWebhookResponseSchema = z.object({
  endpoint: publicWebhookEndpointSchema,
  secret: z.string().min(20),
});
export const createWebhookContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/webhooks",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: createWebhookBodySchema,
  response: createWebhookResponseSchema,
});
