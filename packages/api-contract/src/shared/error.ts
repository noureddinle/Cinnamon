import * as z from "zod";
import { jsonValueSchema } from "@software/types";

export const apiErrorSchema = z.object({
  code: z.string().trim().min(1).max(100),
  message: z.string().trim().min(1),
  details: jsonValueSchema.nullable().optional(),
  requestId: z.string().trim().min(1).max(255).optional(),
});
export type ApiError = z.infer<typeof apiErrorSchema>;

export const validationIssueSchema = z.object({
  path: z.array(z.union([z.string(), z.number().int()])),
  message: z.string(),
  code: z.string().optional(),
});
export type ValidationIssue = z.infer<typeof validationIssueSchema>;

export const validationErrorSchema = apiErrorSchema.extend({
  code: z.literal("validation_error"),
  details: z.array(validationIssueSchema),
});
