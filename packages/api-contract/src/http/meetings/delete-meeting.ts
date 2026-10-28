import { defineEndpoint } from "../../shared/endpoint.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";
import { acknowledgementSchema } from "../../shared/response.js";

export const deleteMeetingContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  response: acknowledgementSchema,
});
