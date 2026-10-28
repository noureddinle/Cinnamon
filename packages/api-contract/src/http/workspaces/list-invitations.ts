import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { publicWorkspaceInvitationSchema } from "./public-invitation.js";

export const listWorkspaceInvitationsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/invitations",
  auth: "workspace",
  params: workspacePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(publicWorkspaceInvitationSchema),
});
