import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { base64Schema } from "./hash.js";
import { jsonObjectSchema } from "./json.js";
import { uuidSchema } from "./uuid.js";

export const integrationStatusSchema = z.enum([
  "active",
  "reauth_required",
  "disabled",
  "error",
]);
export type IntegrationStatus = z.infer<typeof integrationStatusSchema>;

export const integrationSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  createdByUserId: uuidSchema.nullable(),
  provider: z.string().trim().min(1).max(50),
  externalAccountId: z.string().max(255).nullable(),
  displayName: z.string().max(255).nullable(),
  credentialsCiphertext: base64Schema.nullable(),
  configuration: jsonObjectSchema,
  status: integrationStatusSchema,
  tokenExpiresAt: timestampSchema.nullable(),
  lastSyncedAt: timestampSchema.nullable(),
  syncCursor: z.string().nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type Integration = z.infer<typeof integrationSchema>;
