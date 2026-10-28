import { workspaceMemberSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listWorkspaceMembersContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/members",
  auth: "workspace",
  params: workspacePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(workspaceMemberSchema),
});
