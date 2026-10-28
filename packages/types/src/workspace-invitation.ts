import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { emailSchema } from "./email.js";
import { sha256HexSchema } from "./hash.js";
import { uuidSchema } from "./uuid.js";

export const workspaceInvitationRoleSchema = z.enum(["admin", "member", "viewer"]);
export type WorkspaceInvitationRole = z.infer<typeof workspaceInvitationRoleSchema>;

export const workspaceInvitationSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  email: emailSchema,
  role: workspaceInvitationRoleSchema,
  tokenHash: sha256HexSchema,
  invitedByUserId: uuidSchema.nullable(),
  expiresAt: timestampSchema,
  acceptedAt: timestampSchema.nullable(),
  revokedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
}).refine(
  (value) => Date.parse(value.expiresAt) > Date.parse(value.createdAt),
  {
    message: "expiresAt must be after createdAt",
    path: ["expiresAt"],
  },
);

export type WorkspaceInvitation = z.infer<typeof workspaceInvitationSchema>;
