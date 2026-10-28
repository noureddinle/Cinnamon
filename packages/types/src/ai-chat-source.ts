import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { similarityScoreSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const aiChatSourceSchema = z.object({
  id: uuidSchema,
  messageId: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema,
  chunkId: z.string().trim().min(1).max(128),
  sourceLabel: z.string().max(50).nullable(),
  score: similarityScoreSchema.nullable(),
  createdAt: timestampSchema,
});

export type AiChatSource = z.infer<typeof aiChatSourceSchema>;
