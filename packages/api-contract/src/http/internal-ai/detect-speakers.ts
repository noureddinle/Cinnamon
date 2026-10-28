import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";

export const internalSpeakerDetectionOptionsSchema = z.object({
  numSpeakers: z.coerce.number().int().min(1).max(20).nullable().optional(),
  minSpeakers: z.coerce.number().int().min(1).max(20).nullable().optional(),
  maxSpeakers: z.coerce.number().int().min(1).max(20).nullable().optional(),
});
export const internalSpeakerTurnSchema = z.object({ speaker: z.string().min(1), start: z.number().nonnegative(), end: z.number().positive() });
export const internalSpeakerDetectionResponseSchema = z.object({ speakerCount: z.number().int().nonnegative(), turns: z.array(internalSpeakerTurnSchema) });
export const internalDetectSpeakersContract = defineEndpoint({
  method: "POST",
  path: "/v1/speakers/detect",
  auth: "internal",
  requestFormat: "multipart",
  fileField: "audio",
  body: internalSpeakerDetectionOptionsSchema,
  response: internalSpeakerDetectionResponseSchema,
});
