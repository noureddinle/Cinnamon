import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { authTokensSchema } from "./register.js";

export const refreshTokenBodySchema = z.object({ refreshToken: z.string().min(1) });
export const refreshTokenContract = defineEndpoint({
  method: "POST",
  path: "/v1/auth/refresh",
  auth: "public",
  requestFormat: "json",
  body: refreshTokenBodySchema,
  response: authTokensSchema,
  errors: { 401: apiErrorSchema },
});
