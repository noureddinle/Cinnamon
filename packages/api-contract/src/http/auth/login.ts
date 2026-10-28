import * as z from "zod";
import { emailSchema, userSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema, validationErrorSchema } from "../../shared/error.js";
import { authTokensSchema } from "./register.js";

export const loginBodySchema = z.object({
  email: emailSchema,
  password: z.string().min(1).max(128),
});

export const loginResponseSchema = z.object({ user: userSchema, tokens: authTokensSchema });

export const loginContract = defineEndpoint({
  method: "POST",
  path: "/v1/auth/login",
  auth: "public",
  requestFormat: "json",
  body: loginBodySchema,
  response: loginResponseSchema,
  errors: { 401: apiErrorSchema, 422: validationErrorSchema },
});
