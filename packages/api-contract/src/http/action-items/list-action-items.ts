import * as z from "zod";
import { actionItemPrioritySchema, actionItemSchema, actionItemStatusSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listActionItemsQuerySchema = cursorPaginationQuerySchema.extend({
  status: actionItemStatusSchema.optional(),
  priority: actionItemPrioritySchema.optional(),
  assignee: z.string().trim().min(1).max(255).optional(),
});
export const listActionItemsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/action-items",
  auth: "workspace",
  params: workspacePathSchema,
  query: listActionItemsQuerySchema,
  response: cursorPageSchema(actionItemSchema),
});
