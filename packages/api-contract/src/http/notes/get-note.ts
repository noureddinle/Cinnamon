import * as z from "zod";
import { noteSchema, noteVersionSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";

export const notePathSchema = z.object({ workspaceId: uuidSchema, noteId: uuidSchema });
export const noteDetailsResponseSchema = z.object({ note: noteSchema, currentVersion: noteVersionSchema });
export const getNoteContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/notes/:noteId",
  auth: "workspace",
  params: notePathSchema,
  response: noteDetailsResponseSchema,
  errors: { 404: apiErrorSchema },
});
