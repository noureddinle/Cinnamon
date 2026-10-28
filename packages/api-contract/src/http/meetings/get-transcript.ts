import * as z from "zod";
import { speakerSchema, transcriptSegmentSchema, transcriptVersionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const meetingTranscriptResponseSchema = z.object({
  version: transcriptVersionSchema,
  speakers: z.array(speakerSchema),
  segments: z.array(transcriptSegmentSchema),
});

export const getMeetingTranscriptContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/transcript",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  response: meetingTranscriptResponseSchema,
  errors: { 404: apiErrorSchema },
});
