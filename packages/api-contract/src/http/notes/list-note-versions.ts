import { noteVersionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { notePathSchema } from "./get-note.js";

export const listNoteVersionsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/notes/:noteId/versions",
  auth: "workspace",
  params: notePathSchema,
  query: cursorPaginationQuerySchema,
  response: cursorPageSchema(noteVersionSchema),
});
