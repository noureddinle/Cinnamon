import * as z from "zod";
import { workspaceSchema, workspaceSlugSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { validationErrorSchema } from "../../shared/error.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const updateWorkspaceBodySchema = z.object({
  name: z.string().trim().min(1).max(255).optional(),
  slug: workspaceSlugSchema.optional(),
  defaultTimezone: z.string().trim().min(1).max(64).optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateWorkspaceContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: updateWorkspaceBodySchema,
  response: workspaceSchema,
  errors: { 422: validationErrorSchema },
});
