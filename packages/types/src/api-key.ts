import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { sha256HexSchema } from "./hash.js";
import { uuidSchema } from "./uuid.js";

export const apiKeySchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  createdByUserId: uuidSchema.nullable(),
  name: z.string().trim().min(1).max(255),
  keyPrefix: z.string().trim().min(1).max(32),
  keyHash: sha256HexSchema,
  scopes: z.array(z.string()),
  lastUsedAt: timestampSchema.nullable(),
  expiresAt: timestampSchema.nullable(),
  revokedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
});

export type ApiKey = z.infer<typeof apiKeySchema>;
