import * as z from "zod";
import { noteSchema, noteVersionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const createNoteBodySchema = z.object({
  title: z.string().trim().min(1).max(500).nullable().optional(),
  contentMarkdown: z.string().default(""),
});
export const noteWithVersionSchema = z.object({ note: noteSchema, version: noteVersionSchema });
export const createNoteContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/notes",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  requestFormat: "json",
  body: createNoteBodySchema,
  response: noteWithVersionSchema,
});
