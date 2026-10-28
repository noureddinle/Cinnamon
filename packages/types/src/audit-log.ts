import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { jsonObjectSchema } from "./json.js";
import { uuidSchema } from "./uuid.js";

export const auditLogSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema.nullable(),
  actorUserId: uuidSchema.nullable(),
  action: z.string().trim().min(1).max(150),
  entityType: z.string().max(100).nullable(),
  entityId: uuidSchema.nullable(),
  requestId: z.string().max(255).nullable(),
  ipAddress: z.string().trim().min(1).max(64).nullable(),
  userAgent: z.string().nullable(),
  metadata: jsonObjectSchema,
  createdAt: timestampSchema,
});

export type AuditLog = z.infer<typeof auditLogSchema>;
