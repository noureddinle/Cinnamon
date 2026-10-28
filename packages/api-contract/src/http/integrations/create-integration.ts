import * as z from "zod";
import { jsonObjectSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { publicIntegrationSchema } from "./list-integrations.js";

export const createIntegrationBodySchema = z.object({
  provider: z.string().trim().min(1).max(50),
  displayName: z.string().trim().min(1).max(255).nullable().optional(),
  configuration: jsonObjectSchema.default({}),
});
export const createIntegrationContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/integrations",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: createIntegrationBodySchema,
  response: publicIntegrationSchema,
});
