import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const workspaceRoleSchema = z.enum(["owner", "admin", "member", "viewer"]);
export type WorkspaceRole = z.infer<typeof workspaceRoleSchema>;

export const workspaceMemberStatusSchema = z.enum(["active", "invited", "suspended"]);
export type WorkspaceMemberStatus = z.infer<typeof workspaceMemberStatusSchema>;

export const workspaceMemberSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  userId: uuidSchema,
  role: workspaceRoleSchema,
  status: workspaceMemberStatusSchema,
  joinedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type WorkspaceMember = z.infer<typeof workspaceMemberSchema>;
