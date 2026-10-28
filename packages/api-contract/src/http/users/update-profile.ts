import * as z from "zod";
import { userSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { validationErrorSchema } from "../../shared/error.js";

export const updateProfileBodySchema = z.object({
  displayName: z.string().trim().min(1).max(255).optional(),
  avatarUrl: z.url().nullable().optional(),
  locale: z.string().trim().min(1).max(16).optional(),
  timezone: z.string().trim().min(1).max(64).optional(),
}).refine((value) => Object.keys(value).length > 0, { message: "At least one field is required" });

export const updateProfileContract = defineEndpoint({
  method: "PATCH",
  path: "/v1/users/me",
  auth: "session",
  requestFormat: "json",
  body: updateProfileBodySchema,
  response: userSchema,
  errors: { 422: validationErrorSchema },
});
