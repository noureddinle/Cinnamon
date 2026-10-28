import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const noteStatusSchema = z.enum(["active", "archived"]);
export type NoteStatus = z.infer<typeof noteStatusSchema>;

export const noteSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  authorUserId: uuidSchema.nullable(),
  title: z.string().max(500).nullable(),
  status: noteStatusSchema,
  currentVersion: z.number().int().nonnegative(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type Note = z.infer<typeof noteSchema>;
