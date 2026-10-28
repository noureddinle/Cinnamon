import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";
import { notePathSchema } from "./get-note.js";

export const deleteNoteContract = defineEndpoint({
  method: "DELETE",
  path: "/v1/workspaces/:workspaceId/notes/:noteId",
  auth: "workspace",
  params: notePathSchema,
  response: acknowledgementSchema,
});
