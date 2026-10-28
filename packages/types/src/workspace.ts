import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const workspaceStatusSchema = z.enum(["active", "suspended", "closed"]);
export type WorkspaceStatus = z.infer<typeof workspaceStatusSchema>;

export const workspaceSlugSchema = z
  .string()
  .min(1)
  .max(100)
  .regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/);

export const workspaceSchema = z.object({
  id: uuidSchema,
  ownerUserId: uuidSchema,
  name: z.string().trim().min(1).max(255),
  slug: workspaceSlugSchema,
  planCode: z.string().trim().min(1).max(50),
  status: workspaceStatusSchema,
  defaultTimezone: z.string().trim().min(1).max(64),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type Workspace = z.infer<typeof workspaceSchema>;
