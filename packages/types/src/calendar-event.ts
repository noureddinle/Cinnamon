import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { jsonArraySchema, jsonObjectSchema } from "./json.js";
import { uuidSchema } from "./uuid.js";

export const calendarEventStatusSchema = z.enum([
  "confirmed",
  "tentative",
  "cancelled",
]);
export type CalendarEventStatus = z.infer<typeof calendarEventStatusSchema>;

export const calendarEventSchema = z.object({
  id: uuidSchema,
  workspaceId: uuidSchema,
  integrationId: uuidSchema.nullable(),
  meetingId: uuidSchema.nullable(),
  provider: z.string().trim().min(1).max(50),
  externalEventId: z.string().trim().min(1).max(255),
  title: z.string().max(500).nullable(),
  description: z.string().nullable(),
  startsAt: timestampSchema,
  endsAt: timestampSchema,
  timezone: z.string().trim().min(1).max(64),
  attendees: jsonArraySchema,
  meetingUrl: z.string().nullable(),
  status: calendarEventStatusSchema,
  rawPayload: jsonObjectSchema,
  lastSyncedAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
}).refine(
  (value) => Date.parse(value.endsAt) >= Date.parse(value.startsAt),
  {
    message: "endsAt must be greater than or equal to startsAt",
    path: ["endsAt"],
  },
);

export type CalendarEvent = z.infer<typeof calendarEventSchema>;
