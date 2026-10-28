import * as z from "zod";
import { emailSchema, timestampSchema, uuidSchema } from "@software/types";
import { internalMeetingAnalysisResponseSchema } from "../http/internal-ai/analyze-meeting.js";
import { internalTranscriptionResponseSchema } from "../http/internal-ai/transcribe.js";

export const meetingJobParticipantSchema = z.object({
  name: z.string().trim().min(1).max(255),
  email: emailSchema.nullable().optional(),
  speakerId: z.string().nullable().optional(),
});

export const meetingProcessingJobSchema = z.object({
  schemaVersion: z.literal(1),
  type: z.literal("meeting.process"),
  jobId: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  audioUri: z.string().trim().min(5).max(2048),
  title: z.string().max(500).nullable().optional(),
  startedAt: timestampSchema.nullable().optional(),
  participants: z.array(meetingJobParticipantSchema).default([]),
  userNotes: z.string().nullable().optional(),
  language: z.string().trim().min(2).max(16).nullable().optional(),
  numSpeakers: z.number().int().min(1).max(20).nullable().optional(),
  minSpeakers: z.number().int().min(1).max(20).nullable().optional(),
  maxSpeakers: z.number().int().min(1).max(20).nullable().optional(),
  requestedAt: timestampSchema,
});
export type MeetingProcessingJob = z.infer<typeof meetingProcessingJobSchema>;

export const meetingProcessingArtifactSchema = z.object({
  jobId: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  transcript: internalTranscriptionResponseSchema,
  analysis: internalMeetingAnalysisResponseSchema,
  speakerCount: z.number().int().nonnegative(),
  indexedChunks: z.number().int().nonnegative(),
  completedAt: timestampSchema,
});
export type MeetingProcessingArtifact = z.infer<typeof meetingProcessingArtifactSchema>;

export const meetingProcessedEventSchema = z.object({
  schemaVersion: z.literal(1),
  type: z.literal("meeting.processed"),
  jobId: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  resultUri: z.string().trim().min(5).max(2048),
  indexedChunks: z.number().int().nonnegative(),
  completedAt: timestampSchema,
});

export const meetingFailedEventSchema = z.object({
  schemaVersion: z.literal(1),
  type: z.literal("meeting.failed"),
  jobId: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  errorCode: z.string().trim().min(1).max(255),
  message: z.string().trim().min(1).max(2000),
  failedAt: timestampSchema,
});

export const meetingJobResultEventSchema = z.discriminatedUnion("type", [meetingProcessedEventSchema, meetingFailedEventSchema]);
export type MeetingJobResultEvent = z.infer<typeof meetingJobResultEventSchema>;
