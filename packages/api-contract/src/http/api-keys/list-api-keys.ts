import { apiKeySchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const publicApiKeySchema = apiKeySchema.omit({ keyHash: true });
export const listApiKeysContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/api-keys",
  auth: "workspace",
  params: workspacePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(publicApiKeySchema),
});
