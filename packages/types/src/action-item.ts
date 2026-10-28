import * as z from "zod";
import { dateSchema, timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const actionItemPrioritySchema = z.enum([
  "low",
  "normal",
  "high",
  "urgent",
]);
export type ActionItemPriority = z.infer<typeof actionItemPrioritySchema>;

export const actionItemStatusSchema = z.enum([
  "open",
  "in_progress",
  "completed",
  "cancelled",
]);
export type ActionItemStatus = z.infer<typeof actionItemStatusSchema>;

export const actionItemSchema = z.object({
  id: uuidSchema,
  meetingAnalysisId: uuidSchema,
  task: z.string().trim().min(1),
  description: z.string().nullable(),
  assigneeUserId: uuidSchema.nullable(),
  assigneeName: z.string().max(255).nullable(),
  dueDate: dateSchema.nullable(),
  priority: actionItemPrioritySchema,
  status: actionItemStatusSchema,
  completedAt: timestampSchema.nullable(),
  sourceSegmentIds: z.array(z.number().int().nonnegative()),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
});

export type ActionItem = z.infer<typeof actionItemSchema>;
