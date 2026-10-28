import * as z from "zod";
import { actionItemSchema, decisionSchema, meetingAnalysisSchema, meetingTopicSchema, topicSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const analysisTopicSchema = z.object({ link: meetingTopicSchema, topic: topicSchema });
export const meetingAnalysisResponseSchema = z.object({
  analysis: meetingAnalysisSchema,
  decisions: z.array(decisionSchema),
  actionItems: z.array(actionItemSchema),
  topics: z.array(analysisTopicSchema),
});

export const getMeetingAnalysisContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/analysis",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  response: meetingAnalysisResponseSchema,
  errors: { 404: apiErrorSchema },
});
