import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";
import { workspaceMemberPathSchema } from "./update-member.js";

export const removeWorkspaceMemberContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/members/:memberId",
  auth: "workspace",
  params: workspaceMemberPathSchema,
  response: acknowledgementSchema,
});
