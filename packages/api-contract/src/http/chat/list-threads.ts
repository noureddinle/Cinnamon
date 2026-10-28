import * as z from "zod";
import { aiChatScopeSchema, aiChatThreadSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listChatThreadsQuerySchema = cursorPaginationQuerySchema.extend({
  scope: aiChatScopeSchema.optional(),
  meetingId: uuidSchema.optional(),
});
export const listChatThreadsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/chat/threads",
  auth: "workspace",
  params: workspacePathSchema,
  query: listChatThreadsQuerySchema,
  response: cursorPageSchema(aiChatThreadSchema),
});
