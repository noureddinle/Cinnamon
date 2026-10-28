import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const meetingStatusSchema = z.enum([
  "scheduled",
  "live",
  "completed",
  "cancelled",
]);
export type MeetingStatus = z.infer<typeof meetingStatusSchema>;

export const meetingProcessingStatusSchema = z.enum([
  "pending",
  "queued",
  "processing",
  "completed",
  "failed",
]);
export type MeetingProcessingStatus = z.infer<typeof meetingProcessingStatusSchema>;

export const meetingSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  createdByUserId: uuidSchema.nullable(),
  integrationId: uuidSchema.nullable(),
  externalId: z.string().max(255).nullable(),
  source: z.string().trim().min(1).max(50),
  title: z.string().max(500).nullable(),
  description: z.string().nullable(),
  status: meetingStatusSchema,
  processingStatus: meetingProcessingStatusSchema,
  language: z.string().max(16).nullable(),
  timezone: z.string().trim().min(1).max(64),
  startedAt: timestampSchema.nullable(),
  endedAt: timestampSchema.nullable(),
  rawAudioUri: z.string().nullable(),
  recordingUri: z.string().nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
}).refine(
  (value) =>
    value.startedAt === null ||
    value.endedAt === null ||
    Date.parse(value.endedAt) >= Date.parse(value.startedAt),
  {
    message: "endedAt must be greater than or equal to startedAt",
    path: ["endedAt"],
  },
);

export type Meeting = z.infer<typeof meetingSchema>;
