import * as z from "zod";
import { aiChatMessageSchema, aiChatSourceSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { chatThreadPathSchema } from "./list-messages.js";

export const askQuestionBodySchema = z.object({
  question: z.string().trim().min(2).max(4000),
  topK: z.number().int().min(1).max(20).default(8),
});
export const askQuestionResponseSchema = z.object({
  userMessage: aiChatMessageSchema,
  assistantMessage: aiChatMessageSchema,
  sources: z.array(aiChatSourceSchema),
});
export const askQuestionContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/chat/threads/:threadId/messages",
  auth: "workspace",
  params: chatThreadPathSchema,
  requestFormat: "json",
  body: askQuestionBodySchema,
  response: askQuestionResponseSchema,
});
