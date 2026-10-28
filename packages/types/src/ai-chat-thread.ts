import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const aiChatScopeSchema = z.enum(["meeting", "workspace"]);
export type AiChatScope = z.infer<typeof aiChatScopeSchema>;

export const aiChatThreadSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  meetingId: uuidSchema.nullable(),
  createdByUserId: uuidSchema.nullable(),
  scope: aiChatScopeSchema,
  title: z.string().max(500).nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
}).refine(
  (value) => value.scope === "workspace" || value.meetingId !== null,
  {
    message: "meetingId is required when scope is meeting",
    path: ["meetingId"],
  },
);

export type AiChatThread = z.infer<typeof aiChatThreadSchema>;
