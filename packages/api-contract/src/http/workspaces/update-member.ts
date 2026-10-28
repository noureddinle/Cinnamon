import * as z from "zod";
import { uuidSchema, workspaceMemberSchema, workspaceRoleSchema, workspaceMemberStatusSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";

export const workspaceMemberPathSchema = z.object({ workspaceId: uuidSchema, memberId: uuidSchema });
export const updateWorkspaceMemberBodySchema = z.object({
  role: workspaceRoleSchema.optional(),
  status: workspaceMemberStatusSchema.optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateWorkspaceMemberContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/members/:memberId",
  auth: "workspace",
  params: workspaceMemberPathSchema,
  requestFormat: "json",
  body: updateWorkspaceMemberBodySchema,
  response: workspaceMemberSchema,
});
