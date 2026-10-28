import * as z from "zod";
import { workspaceInvitationSchema } from "@software/types";

// Project the fields before applying the expiry refinement: Zod cannot omit
// fields from an object that already has an object-level refinement.
export const publicWorkspaceInvitationSchema = z
  .object(workspaceInvitationSchema.shape)
  .omit({ tokenHash: true })
  .refine(
    (value) => Date.parse(value.expiresAt) > Date.parse(value.createdAt),
    {
      message: "expiresAt must be after createdAt",
      path: ["expiresAt"],
    },
  );

export type PublicWorkspaceInvitation = z.infer<typeof publicWorkspaceInvitationSchema>;
