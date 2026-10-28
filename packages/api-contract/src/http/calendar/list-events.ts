import * as z from "zod";
import { calendarEventSchema, timestampSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listCalendarEventsQuerySchema = cursorPaginationQuerySchema.extend({
  from: timestampSchema.optional(),
  to: timestampSchema.optional(),
  provider: z.string().trim().min(1).max(50).optional(),
});
export const listCalendarEventsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/calendar/events",
  auth: "workspace",
  params: workspacePathSchema,
  query: listCalendarEventsQuerySchema,
  response: cursorPageSchema(calendarEventSchema),
});
