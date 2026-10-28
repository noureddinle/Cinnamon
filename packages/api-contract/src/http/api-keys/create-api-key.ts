import * as z from "zod";
import { timestampSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { publicApiKeySchema } from "./list-api-keys.js";

export const createApiKeyBodySchema = z.object({
  name: z.string().trim().min(1).max(255),
  scopes: z.array(z.string().trim().min(1).max(100)).min(1),
  expiresAt: timestampSchema.nullable().optional(),
});
export const createApiKeyResponseSchema = z.object({
  apiKey: publicApiKeySchema,
  secret: z.string().min(20),
});
export const createApiKeyContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/api-keys",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: createApiKeyBodySchema,
  response: createApiKeyResponseSchema,
});
