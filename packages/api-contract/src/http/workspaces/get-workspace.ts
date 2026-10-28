import { workspaceSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const getWorkspaceContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId",
  auth: "workspace",
  params: workspacePathSchema,
  response: workspaceSchema,
  errors: { 404: apiErrorSchema },
});
