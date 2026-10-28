import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import {
  probabilitySchema,
  positiveSecondsSchema,
  secondsSchema,
} from "./number.js";
import { uuidSchema } from "./uuid.js";
import { transcriptWordSchema } from "./transcript-word.js";

export const transcriptSegmentSchema = z.object({
  id: uuidSchema,
  transcriptVersionId: uuidSchema,
  segmentId: z.number().int().nonnegative(),
  speakerId: uuidSchema.nullable(),
  startSeconds: secondsSchema,
  endSeconds: positiveSecondsSchema,
  text: z.string().trim().min(1),
  confidence: probabilitySchema.nullable(),
  words: z.array(transcriptWordSchema),
  createdAt: timestampSchema,
}).refine(
  (value) => value.endSeconds > value.startSeconds,
  {
    message: "endSeconds must be greater than startSeconds",
    path: ["endSeconds"],
  },
);

export type TranscriptSegment = z.infer<typeof transcriptSegmentSchema>;
