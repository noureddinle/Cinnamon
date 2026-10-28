import * as z from "zod";
import { meetingParticipantSchema, meetingSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const meetingDetailsResponseSchema = z.object({
  meeting: meetingSchema,
  participants: z.array(meetingParticipantSchema),
});

export const getMeetingContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  response: meetingDetailsResponseSchema,
  errors: { 404: apiErrorSchema },
});
