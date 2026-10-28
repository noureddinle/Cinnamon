import { subscriptionSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { apiErrorSchema } from "../../shared/error.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const getSubscriptionContract = defineEndpoint({
  method: "GET",
  path: "/v1/workspaces/:workspaceId/billing/subscription",
  auth: "workspace",
  params: workspacePathSchema,
  response: subscriptionSchema,
  errors: { 404: apiErrorSchema },
});
