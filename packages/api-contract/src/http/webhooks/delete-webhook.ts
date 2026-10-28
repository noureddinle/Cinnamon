import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";
import { webhookPathSchema } from "./update-webhook.js";

export const deleteWebhookContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/webhooks/:webhookId",
  auth: "workspace",
  params: webhookPathSchema,
  response: acknowledgementSchema,
});
