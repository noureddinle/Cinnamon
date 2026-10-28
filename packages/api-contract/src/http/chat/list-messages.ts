import * as z from "zod";
import { aiChatMessageSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";

export const chatThreadPathSchema = z.object({ workspaceId: uuidSchema, threadId: uuidSchema });
export const listChatMessagesContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/chat/threads/:threadId/messages",
  auth: "workspace",
  params: chatThreadPathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(aiChatMessageSchema),
});
