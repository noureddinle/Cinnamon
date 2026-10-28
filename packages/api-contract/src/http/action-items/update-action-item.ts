import * as z from "zod";
import { actionItemPrioritySchema, actionItemSchema, actionItemStatusSchema, dateSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";

export const actionItemPathSchema = z.object({ workspaceId: uuidSchema, actionItemId: uuidSchema });
export const updateActionItemBodySchema = z.object({
  task: z.string().trim().min(1).optional(),
  description: z.string().nullable().optional(),
  assigneeUserId: uuidSchema.nullable().optional(),
  assigneeName: z.string().trim().min(1).max(255).nullable().optional(),
  dueDate: dateSchema.nullable().optional(),
  priority: actionItemPrioritySchema.optional(),
  status: actionItemStatusSchema.optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateActionItemContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/action-items/:actionItemId",
  auth: "workspace",
  params: actionItemPathSchema,
  requestFormat: "json",
  body: updateActionItemBodySchema,
  response: actionItemSchema,
});
