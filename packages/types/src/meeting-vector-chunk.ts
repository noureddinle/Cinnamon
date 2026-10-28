import * as z from "zod";
import { embeddingVectorSchema } from "./embedding-vector.js";
import { timestampSchema } from "./date-time.js";
import { positiveTokenCountSchema, secondsSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";


export const meetingVectorChunkSchema = z.object({
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  transcriptVersionId: uuidSchema.nullable(),
  chunkId: z.string().trim().min(1).max(128),
  sequence: z.number().int().nonnegative(),
  text: z.string().trim().min(1),
  startSeconds: secondsSchema,
  endSeconds: secondsSchema,
  tokenCount: positiveTokenCountSchema,
  speakers: z.array(z.string()),
  segmentIds: z.array(z.number().int().nonnegative()),
  overlapSegmentIds: z.array(z.number().int().nonnegative()),
  embeddingModel: z.string().trim().min(1).max(255),
  embedding: embeddingVectorSchema,
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
}).refine(
  (value) => value.endSeconds > value.startSeconds,
  {
    message: "endSeconds must be greater than startSeconds",
    path: ["endSeconds"],
  },
);

export type MeetingVectorChunk = z.infer<typeof meetingVectorChunkSchema>;
