import * as z from "zod";
import { uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { publicApiKeySchema } from "./list-api-keys.js";

export const apiKeyPathSchema = z.object({ workspaceId: uuidSchema, apiKeyId: uuidSchema });
export const revokeApiKeyContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/api-keys/:apiKeyId/revoke",
  auth: "workspace",
  params: apiKeyPathSchema,
  response: publicApiKeySchema,
});
