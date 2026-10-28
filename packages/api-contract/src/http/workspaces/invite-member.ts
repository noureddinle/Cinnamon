import * as z from "zod";
import { emailSchema, workspaceInvitationRoleSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema, validationErrorSchema } from "../../shared/error.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { publicWorkspaceInvitationSchema } from "./public-invitation.js";

export const inviteWorkspaceMemberBodySchema = z.object({
  email: emailSchema,
  role: workspaceInvitationRoleSchema,
});

export const inviteWorkspaceMemberContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/invitations",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: inviteWorkspaceMemberBodySchema,
  response: publicWorkspaceInvitationSchema,
  errors: { 409: apiErrorSchema, 422: validationErrorSchema },
});
