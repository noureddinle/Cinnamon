import * as z from "zod";
import { uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";

export const workspaceInvitationPathSchema = z.object({
  workspaceId: uuidSchema,
  invitationId: uuidSchema,
});

export const revokeWorkspaceInvitationContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/invitations/:invitationId",
  auth: "workspace",
  params: workspaceInvitationPathSchema,
  response: acknowledgementSchema,
});
