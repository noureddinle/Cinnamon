import * as z from "zod";
import { meetingProcessingStatusSchema, meetingSchema, meetingStatusSchema, timestampSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listMeetingsQuerySchema = cursorPaginationQuerySchema.extend({
  status: meetingStatusSchema.optional(),
  processingStatus: meetingProcessingStatusSchema.optional(),
  search: z.string().trim().min(1).max(255).optional(),
  from: timestampSchema.optional(),
  to: timestampSchema.optional(),
});

export const listMeetingsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/meetings",
  auth: "workspace",
  params: workspacePathSchema,
  query: listMeetingsQuerySchema,
  response: cursorPageSchema(meetingSchema),
});
