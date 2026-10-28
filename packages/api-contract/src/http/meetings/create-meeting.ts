import * as z from "zod";
import { meetingSchema, timestampSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { validationErrorSchema } from "../../shared/error.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const createMeetingBodySchema = z.object({
  integrationId: uuidSchema.nullable().optional(),
  externalId: z.string().trim().min(1).max(255).nullable().optional(),
  source: z.string().trim().min(1).max(50),
  title: z.string().trim().min(1).max(500).nullable().optional(),
  description: z.string().nullable().optional(),
  language: z.string().trim().min(2).max(16).nullable().optional(),
  timezone: z.string().trim().min(1).max(64),
  startedAt: timestampSchema.nullable().optional(),
});

export const createMeetingContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/meetings",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: createMeetingBodySchema,
  response: meetingSchema,
  errors: { 422: validationErrorSchema },
});
