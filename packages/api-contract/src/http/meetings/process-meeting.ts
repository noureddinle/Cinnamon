import * as z from "zod";
import { uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const processMeetingBodySchema = z.object({
  audioUri: z.string().trim().min(5).max(2048),
  userNotes: z.string().nullable().optional(),
  language: z.string().trim().min(2).max(16).nullable().optional(),
  numSpeakers: z.number().int().min(1).max(20).nullable().optional(),
  minSpeakers: z.number().int().min(1).max(20).nullable().optional(),
  maxSpeakers: z.number().int().min(1).max(20).nullable().optional(),
}).superRefine((value, ctx) => {
  if (value.numSpeakers != null && (value.minSpeakers != null || value.maxSpeakers != null)) {
    ctx.addIssue({ code: "custom", message: "numSpeakers cannot be combined with minSpeakers/maxSpeakers" });
  }
  if (value.minSpeakers != null && value.maxSpeakers != null && value.minSpeakers > value.maxSpeakers) {
    ctx.addIssue({ code: "custom", path: ["maxSpeakers"], message: "maxSpeakers must be >= minSpeakers" });
  }
});

export const processMeetingResponseSchema = z.object({
  jobId: uuidSchema,
  status: z.literal("queued"),
});

export const processMeetingContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/process",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  requestFormat: "json",
  body: processMeetingBodySchema,
  response: processMeetingResponseSchema,
  errors: { 409: apiErrorSchema },
});
