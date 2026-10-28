import { workspaceSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";

export const listWorkspacesContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces",
  auth: "session",
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(workspaceSchema),
});
