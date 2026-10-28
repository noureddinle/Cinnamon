import { noteSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";

export const listNotesContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/notes",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(noteSchema),
});
