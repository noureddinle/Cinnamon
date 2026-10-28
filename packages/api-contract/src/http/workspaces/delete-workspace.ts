import { defineEndpoint } from "../../shared/endpoint.js";
import { workspacePathSchema } from "../../shared/path-params.js";
import { acknowledgementSchema } from "../../shared/response.js";

export const deleteWorkspaceContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId",
  auth: "workspace",
  params: workspacePathSchema,
  response: acknowledgementSchema,
});
