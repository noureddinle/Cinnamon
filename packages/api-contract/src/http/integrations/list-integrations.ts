import { integrationSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const publicIntegrationSchema = integrationSchema.omit({ credentialsCiphertext: true });
export const listIntegrationsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/integrations",
  auth: "workspace",
  params: workspacePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(publicIntegrationSchema),
});
