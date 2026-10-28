import * as z from "zod";
import { emailSchema } from "./email.js";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const userStatusSchema = z.enum(["active", "suspended", "disabled"]);
export type UserStatus = z.infer<typeof userStatusSchema>;

export const userSchema = z.object({
  id: uuidSchema,
  email: emailSchema,
  displayName: z.string().trim().min(1).max(255),
  avatarUrl: z.url().nullable(),
  locale: z.string().trim().min(1).max(16),
  timezone: z.string().trim().min(1).max(64),
  status: userStatusSchema,
  lastLoginAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
  deletedAt: timestampSchema.nullable(),
});

export type User = z.infer<typeof userSchema>;
