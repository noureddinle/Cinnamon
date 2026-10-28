import * as z from "zod";
import { emailSchema, userSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema, validationErrorSchema } from "../../shared/error.js";
import { passwordSchema } from "../../shared/password.js";

export const registerBodySchema = z.object({
  email: emailSchema,
  password: passwordSchema,
  displayName: z.string().trim().min(1).max(255),
});

export const authTokensSchema = z.object({
  accessToken: z.string().min(1),
  refreshToken: z.string().min(1),
  expiresIn: z.number().int().positive(),
  tokenType: z.literal("Bearer"),
});

export const registerResponseSchema = z.object({
  user: userSchema,
  tokens: authTokensSchema,
});

export const registerContract = defineEndpoint({
  method: "POST",
  path: "/v1/auth/register",
  auth: "public",
  requestFormat: "json",
  body: registerBodySchema,
  response: registerResponseSchema,
  errors: { 409: apiErrorSchema, 422: validationErrorSchema },
});
