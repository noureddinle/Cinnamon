import * as z from "zod";
import { uuidSchema } from "@software/types";

export const transcriptionWsStartSchema = z.object({
  type: z.literal("start"),
  language: z.string().trim().min(2).max(16).nullable().optional(),
  audioFormat: z.literal("pcm_s16le").default("pcm_s16le"),
  sampleRate: z.number().int().min(8000).max(96000).default(16000),
  channels: z.literal(1).default(1),
  flushSeconds: z.number().min(0.5).max(10).default(3),
});

export const transcriptionWsStopSchema = z.object({ type: z.literal("stop") });
export const transcriptionWsPingSchema = z.object({ type: z.literal("ping"), requestId: z.string().max(255).nullable().optional() });

export const transcriptionWsClientMessageSchema = z.discriminatedUnion("type", [
  transcriptionWsStartSchema,
  transcriptionWsStopSchema,
  transcriptionWsPingSchema,
]);
export type TranscriptionWsClientMessage = z.infer<typeof transcriptionWsClientMessageSchema>;

export const transcriptionWsChunkSchema = z.object({
  sessionId: z.string().trim().min(1).max(255),
  sequence: z.number().int().nonnegative(),
  text: z.string(),
  start: z.number().nonnegative(),
  end: z.number().positive(),
  isFinal: z.boolean(),
});

export const transcriptionWsReadySchema = z.object({
  type: z.literal("ready"),
  sessionId: z.string().trim().min(1).max(255),
  connectionId: z.string().trim().min(1).max(255),
  audioFormat: z.literal("pcm_s16le"),
  sampleRate: z.number().int().positive(),
  channels: z.literal(1),
});
export const transcriptionWsTranscriptSchema = z.object({ type: z.literal("transcript"), chunk: transcriptionWsChunkSchema });
export const transcriptionWsPongSchema = z.object({ type: z.literal("pong"), requestId: z.string().max(255).nullable().optional() });
export const transcriptionWsStoppedSchema = z.object({ type: z.literal("stopped"), sessionId: z.string().trim().min(1).max(255) });
export const transcriptionWsErrorSchema = z.object({ type: z.literal("error"), code: z.string().min(1).max(100), message: z.string().min(1), retryable: z.boolean().default(false) });

export const transcriptionWsServerMessageSchema = z.discriminatedUnion("type", [
  transcriptionWsReadySchema,
  transcriptionWsTranscriptSchema,
  transcriptionWsPongSchema,
  transcriptionWsStoppedSchema,
  transcriptionWsErrorSchema,
]);
export type TranscriptionWsServerMessage = z.infer<typeof transcriptionWsServerMessageSchema>;

export const transcriptionWebSocketContract = {
  path: "/ws/transcription/:sessionId",
  auth: "realtime-token" as const,
  pathParams: z.object({ sessionId: z.string().trim().min(1).max(255) }),
  clientTextMessage: transcriptionWsClientMessageSchema,
  clientBinaryFormat: "pcm_s16le" as const,
  serverMessage: transcriptionWsServerMessageSchema,
};
