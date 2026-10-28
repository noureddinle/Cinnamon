import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { tokenCountSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const aiChatRoleSchema = z.enum(["system", "user", "assistant", "tool"]);
export type AiChatRole = z.infer<typeof aiChatRoleSchema>;

export const aiChatMessageSchema = z.object({
  id: uuidSchema,
  threadId: uuidSchema,
  aiRunId: uuidSchema.nullable(),
  role: aiChatRoleSchema,
  content: z.string(),
  modelName: z.string().max(255).nullable(),
  inputTokens: tokenCountSchema,
  outputTokens: tokenCountSchema,
  createdAt: timestampSchema,
});

export type AiChatMessage = z.infer<typeof aiChatMessageSchema>;
