import * as z from "zod";
import { meetingSchema, meetingStatusSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const updateMeetingBodySchema = z.object({
  title: z.string().trim().min(1).max(500).nullable().optional(),
  description: z.string().nullable().optional(),
  status: meetingStatusSchema.optional(),
  language: z.string().trim().min(2).max(16).nullable().optional(),
  timezone: z.string().trim().min(1).max(64).optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateMeetingContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  requestFormat: "json",
  body: updateMeetingBodySchema,
  response: meetingSchema,
});
