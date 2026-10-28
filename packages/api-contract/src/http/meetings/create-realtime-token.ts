import * as z from "zod";
import { timestampSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspaceMeetingPathSchema } from "../../shared/path-params.js";

export const createRealtimeTokenBodySchema = z.object({
  language: z.string().trim().min(2).max(16).nullable().optional(),
});

export const createRealtimeTokenResponseSchema = z.object({
  sessionId: z.string().trim().min(1).max(255),
  token: z.string().min(20),
  expiresAt: timestampSchema,
  websocketUrl: z.url(),
});

export const createRealtimeTokenContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/meetings/:meetingId/realtime-token",
  auth: "workspace",
  params: workspaceMeetingPathSchema,
  requestFormat: "json",
  body: createRealtimeTokenBodySchema,
  response: createRealtimeTokenResponseSchema,
});
