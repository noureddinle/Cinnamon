import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";
import { formBooleanSchema } from "../../shared/form.js";

export const internalTranscriptionOptionsSchema = z.object({
  language: z.string().trim().min(2).max(16).nullable().optional(),
  wordTimestamps: formBooleanSchema.default(true),
  vadEnabled: formBooleanSchema.default(true),
});
export const internalTranscriptionWordSchema = z.object({
  start: z.number().nonnegative(), end: z.number().positive(), text: z.string(), probability: z.number().min(0).max(1).nullable(),
});
export const internalTranscriptionSegmentSchema = z.object({
  id: z.number().int().nonnegative(), start: z.number().nonnegative(), end: z.number().positive(), text: z.string().min(1), speaker: z.string().nullable(), words: z.array(internalTranscriptionWordSchema),
});
export const internalTranscriptionResponseSchema = z.object({
  language: z.string().nullable(), languageProbability: z.number().min(0).max(1).nullable(), duration: z.number().nonnegative(), text: z.string(), segments: z.array(internalTranscriptionSegmentSchema),
});
export const internalTranscribeContract = defineEndpoint({
  method: "POST",
  path: "/v1/stt/transcribe",
  auth: "internal",
  requestFormat: "multipart",
  fileField: "audio",
  body: internalTranscriptionOptionsSchema,
  response: internalTranscriptionResponseSchema,
});
