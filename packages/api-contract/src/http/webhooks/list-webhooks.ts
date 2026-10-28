import { webhookEndpointSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const publicWebhookEndpointSchema = webhookEndpointSchema.omit({ secretHash: true });
export const listWebhooksContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/webhooks",
  auth: "workspace",
  params: workspacePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(publicWebhookEndpointSchema),
});
