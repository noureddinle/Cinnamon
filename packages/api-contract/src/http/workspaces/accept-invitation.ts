import * as z from "zod";
import { workspaceMemberSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";

export const acceptInvitationBodySchema = z.object({ token: z.string().trim().min(20).max(2048) });
export const acceptInvitationContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspace-invitations/accept",
  auth: "session",
  requestFormat: "json",
  body: acceptInvitationBodySchema,
  response: workspaceMemberSchema,
  errors: { 400: apiErrorSchema, 404: apiErrorSchema, 410: apiErrorSchema },
});
