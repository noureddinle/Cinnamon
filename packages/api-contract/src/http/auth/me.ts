import { userSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";

export const getCurrentUserContract = defineEndpoint({
  method: "GET",
  path: "/v1/auth/me",
  auth: "session",
  response: userSchema,
  errors: { 401: apiErrorSchema },
});
