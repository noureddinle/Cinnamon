import * as z from "zod";
import { timestampSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { internalTranscriptionSegmentSchema } from "./transcribe.js";

export const internalMeetingParticipantSchema = z.object({ name: z.string().min(1).max(255), email: z.email().nullable(), speakerId: z.string().nullable() });
export const internalMeetingContextSchema = z.object({ meetingId: uuidSchema, title: z.string().nullable(), startedAt: timestampSchema.nullable(), participants: z.array(internalMeetingParticipantSchema) });
export const internalMeetingAnalysisBodySchema = z.object({ meeting: internalMeetingContextSchema, transcript: z.array(internalTranscriptionSegmentSchema).min(1), userNotes: z.string().nullable().optional() });
export const internalMeetingDecisionSchema = z.object({ decision: z.string().min(1), rationale: z.string().nullable(), owner: z.string().nullable(), sourceSegmentIds: z.array(z.number().int().nonnegative()) });
export const internalMeetingActionItemSchema = z.object({ task: z.string().min(1), assignee: z.string().nullable(), dueDate: z.iso.date().nullable(), sourceSegmentIds: z.array(z.number().int().nonnegative()) });
export const internalMeetingTopicSchema = z.object({ name: z.string().min(1).max(200), summary: z.string().nullable(), sourceSegmentIds: z.array(z.number().int().nonnegative()) });
export const internalMeetingSummarySchema = z.object({ overview: z.string().min(1), keyPoints: z.array(z.string()), sourceSegmentIds: z.array(z.number().int().nonnegative()) });
export const internalMeetingAnalysisResponseSchema = z.object({ meetingId: uuidSchema, title: z.string(), summary: internalMeetingSummarySchema, decisions: z.array(internalMeetingDecisionSchema), actionItems: z.array(internalMeetingActionItemSchema), topics: z.array(internalMeetingTopicSchema) });
export const internalAnalyzeMeetingContract = defineEndpoint({ method: "POST", path: "/v1/meetings/analyze", auth: "internal", requestFormat: "json", body: internalMeetingAnalysisBodySchema, response: internalMeetingAnalysisResponseSchema });
