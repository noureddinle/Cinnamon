import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { secondsSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const meetingTopicSchema = z.object({
  id: uuidSchema,
  meetingAnalysisId: uuidSchema,
  topicId: uuidSchema,
  summary: z.string().nullable(),
  sourceSegmentIds: z.array(z.number().int().nonnegative()),
  firstSeenSeconds: secondsSchema.nullable(),
  lastSeenSeconds: secondsSchema.nullable(),
  createdAt: timestampSchema,
}).refine(
  (value) =>
    value.firstSeenSeconds === null ||
    value.lastSeenSeconds === null ||
    value.lastSeenSeconds >= value.firstSeenSeconds,
  {
    message: "lastSeenSeconds must be greater than or equal to firstSeenSeconds",
    path: ["lastSeenSeconds"],
  },
);

export type MeetingTopic = z.infer<typeof meetingTopicSchema>;
