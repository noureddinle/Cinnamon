import * as z from "zod";
import { noteVersionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { notePathSchema } from "./get-note.js";

export const enhanceNoteBodySchema = z.object({
  instructions: z.string().trim().min(1).max(2000).optional(),
});
export const enhanceNoteContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/notes/:noteId/enhance",
  auth: "workspace",
  params: notePathSchema,
  requestFormat: "json",
  body: enhanceNoteBodySchema,
  response: noteVersionSchema,
});
