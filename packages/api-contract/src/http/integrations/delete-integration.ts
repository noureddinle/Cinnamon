import * as z from "zod";
import { uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";

export const integrationPathSchema = z.object({ workspaceId: uuidSchema, integrationId: uuidSchema });
export const deleteIntegrationContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/integrations/:integrationId",
  auth: "workspace",
  params: integrationPathSchema,
  response: acknowledgementSchema,
});
