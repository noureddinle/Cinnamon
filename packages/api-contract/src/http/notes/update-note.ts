import * as z from "zod";
import { noteVersionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { notePathSchema } from "./get-note.js";

export const updateNoteBodySchema = z.object({
  title: z.string().trim().min(1).max(500).nullable().optional(),
  contentMarkdown: z.string().optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateNoteContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/workspaces/:workspaceId/notes/:noteId",
  auth: "workspace",
  params: notePathSchema,
  requestFormat: "json",
  body: updateNoteBodySchema,
  response: noteVersionSchema,
});
