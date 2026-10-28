import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const topicSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  name: z.string().trim().min(1).max(255),
  normalizedName: z.string(),
  description: z.string().nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type Topic = z.infer<typeof topicSchema>;
