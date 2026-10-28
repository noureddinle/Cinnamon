import * as z from "zod";
import { uuidSchema } from "@software/types";
import { defineEndpoint } from "../../shared/endpoint.js";

export const internalRagQuestionBodySchema = z.object({ workspaceId: uuidSchema, question: z.string().min(2).max(4000), meetingIds: z.array(uuidSchema).nullable().optional(), topK: z.number().int().min(1).max(20).default(8), minScore: z.number().min(-1).max(1).nullable().optional() });
export const internalRagSourceSchema = z.object({ sourceId: z.string(), chunkId: z.string(), meetingId: uuidSchema, sequence: z.number().int().nonnegative(), text: z.string(), start: z.number().nonnegative(), end: z.number().positive(), speakers: z.array(z.string()), segmentIds: z.array(z.number().int().nonnegative()), score: z.number().min(-1).max(1) });
export const internalRagAnswerResponseSchema = z.object({ answer: z.string(), sources: z.array(internalRagSourceSchema), usage: z.object({ inputTokens: z.number().int().nonnegative(), outputTokens: z.number().int().nonnegative() }) });
export const internalRagAnswerContract = defineEndpoint({ method: "POST", path: "/v1/rag/answer", auth: "internal", requestFormat: "json", body: internalRagQuestionBodySchema, response: internalRagAnswerResponseSchema });
