import * as z from "zod";
import { aiChatScopeSchema, aiChatThreadSchema, uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";
import { workspacePathSchema } from "../../shared/path-params.js";

export const createChatThreadBodySchema = z.object({
  scope: aiChatScopeSchema,
  meetingId: uuidSchema.nullable().optional(),
  title: z.string().trim().min(1).max(500).nullable().optional(),
}).superRefine((value, ctx) => {
  if (value.scope === "meeting" && !value.meetingId) {
    ctx.addIssue({ code: "custom", path: ["meetingId"], message: "meetingId is required for meeting scope" });
  }
});

export const createChatThreadContract = defineEndpoint({
  method: "POST",
  path: "/v1/workspaces/:workspaceId/chat/threads",
  auth: "workspace",
  params: workspacePathSchema,
  requestFormat: "json",
  body: createChatThreadBodySchema,
  response: aiChatThreadSchema,
});
