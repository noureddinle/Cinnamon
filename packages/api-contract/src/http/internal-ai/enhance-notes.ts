import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";
import { internalMeetingContextSchema } from "./analyze-meeting.js";
import { internalTranscriptionSegmentSchema } from "./transcribe.js";

export const internalEnhanceNotesBodySchema = z.object({ meeting: internalMeetingContextSchema, transcript: z.array(internalTranscriptionSegmentSchema).min(1), userNotes: z.string().min(1) });
export const internalEnhancedNotesResponseSchema = z.object({ markdown: z.string().min(1), sourceSegmentIds: z.array(z.number().int().nonnegative()) });
export const internalEnhanceNotesContract = defineEndpoint({ method: "POST", path: "/v1/meetings/enhance-notes", auth: "internal", requestFormat: "json", body: internalEnhanceNotesBodySchema, response: internalEnhancedNotesResponseSchema });
