import * as z from "zod";
import { timestampSchema, usageEventSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listUsageQuerySchema = cursorPaginationQuerySchema.extend({
  eventType: z.string().trim().min(1).max(100).optional(),
  from: timestampSchema.optional(),
  to: timestampSchema.optional(),
});
export const listUsageContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/billing/usage",
  auth: "workspace",
  params: workspacePathSchema,
  query: listUsageQuerySchema,
  response: cursorPageSchema(usageEventSchema),
});
