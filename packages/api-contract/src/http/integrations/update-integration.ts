import * as z from "zod";
import { integrationStatusSchema, jsonObjectSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { integrationPathSchema } from "./delete-integration.js";
import { publicIntegrationSchema } from "./list-integrations.js";

export const updateIntegrationBodySchema = z.object({
  displayName: z.string().trim().min(1).max(255).nullable().optional(),
  configuration: jsonObjectSchema.optional(),
  status: integrationStatusSchema.optional(),
}).refine((value) => Object.keys(value).length > 0, {
  message: "At least one field is required",
});

export const updateIntegrationContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/integrations/:integrationId",
  auth: "workspace",
  params: integrationPathSchema,
  requestFormat: "json",
  body: updateIntegrationBodySchema,
  response: publicIntegrationSchema,
});
