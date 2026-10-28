import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { sha256HexSchema } from "./hash.js";
import { uuidSchema } from "./uuid.js";

export const userSessionSchema = z.object({
  id: uuidSchema,
  userId: uuidSchema,
  tokenHash: sha256HexSchema,
  ipAddress: z.string().trim().min(1).max(64).nullable(),
  userAgent: z.string().nullable(),
  expiresAt: timestampSchema,
  revokedAt: timestampSchema.nullable(),
  lastSeenAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
}).refine(
  (value) => Date.parse(value.expiresAt) > Date.parse(value.createdAt),
  {
    message: "expiresAt must be after createdAt",
    path: ["expiresAt"],
  },
);

export type UserSession = z.infer<typeof userSessionSchema>;
