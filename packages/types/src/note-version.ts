import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const noteGeneratedBySchema = z.enum(["user", "ai", "mixed"]);
export type NoteGeneratedBy = z.infer<typeof noteGeneratedBySchema>;

export const noteVersionSchema = z.object({
  id: uuidSchema,
  noteId: uuidSchema,
  version: z.number().int().positive(),
  contentMarkdown: z.string(),
  generatedBy: noteGeneratedBySchema,
  createdByUserId: uuidSchema.nullable(),
  aiRunId: uuidSchema.nullable(),
  createdAt: timestampSchema,
});

export type NoteVersion = z.infer<typeof noteVersionSchema>;
