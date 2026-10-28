import * as z from "zod";
import { auditLogSchema, timestampSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { cursorPageSchema, cursorPaginationQuerySchema } from "../../shared/pagination.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const listAuditLogsQuerySchema = cursorPaginationQuerySchema.extend({
  action: z.string().trim().min(1).max(150).optional(),
  actorUserId: uuidSchema.optional(),
  entityType: z.string().trim().min(1).max(100).optional(),
  entityId: uuidSchema.optional(),
  from: timestampSchema.optional(),
  to: timestampSchema.optional(),
});
export const listAuditLogsContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/audit-logs",
  auth: "workspace",
  params: workspacePathSchema,
  query: listAuditLogsQuerySchema,
  response: cursorPageSchema(auditLogSchema),
});
