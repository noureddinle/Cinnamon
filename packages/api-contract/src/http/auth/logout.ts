import * as z from "zod";
import { defineEndpoint } from "../../shared/endpoint.js";
import { acknowledgementSchema } from "../../shared/response.js";

export const logoutBodySchema = z.object({ refreshToken: z.string().min(1).optional() });
export const logoutContract = defineEndpoint({
  method: "POST",
  path: "/v1/auth/logout",
  auth: "session",
  requestFormat: "json",
  body: logoutBodySchema,
  response: acknowledgementSchema,
});
