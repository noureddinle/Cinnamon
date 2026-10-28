import * as z from "zod";
import { workspaceSchema, workspaceSlugSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema, validationErrorSchema } from "../../shared/error.js";

export const createWorkspaceBodySchema = z.object({
  name: z.string().trim().min(1).max(255),
  slug: workspaceSlugSchema,
  defaultTimezone: z.string().trim().min(1).max(64),
});

export const createWorkspaceContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces",
  auth: "session",
  requestFormat: "json",
  body: createWorkspaceBodySchema,
  response: workspaceSchema,
  errors: { 409: apiErrorSchema, 422: validationErrorSchema },
});
