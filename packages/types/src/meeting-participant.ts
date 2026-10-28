import * as z from "zod";
import { emailSchema } from "./email.js";
import { timestampSchema } from "./date-time.js";
import { uuidSchema } from "./uuid.js";

export const attendanceStatusSchema = z.enum([
  "unknown",
  "invited",
  "attended",
  "declined",
  "tentative",
]);
export type AttendanceStatus = z.infer<typeof attendanceStatusSchema>;

export const meetingParticipantSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  userId: uuidSchema.nullable(),
  speakerId: uuidSchema.nullable(),
  email: emailSchema.nullable(),
  displayName: z.string().max(255).nullable(),
  externalParticipantId: z.string().max(255).nullable(),
  attendanceStatus: attendanceStatusSchema,
  joinedAt: timestampSchema.nullable(),
  leftAt: timestampSchema.nullable(),
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
})
.refine(
  (value) =>
    value.userId !== null ||
    value.email !== null ||
    value.displayName !== null ||
    value.externalParticipantId !== null,
  {
    message: "Participant requires at least one identity field",
    path: ["userId"],
  },
)
.refine(
  (value) =>
    value.joinedAt === null ||
    value.leftAt === null ||
    Date.parse(value.leftAt) >= Date.parse(value.joinedAt),
  {
    message: "leftAt must be greater than or equal to joinedAt",
    path: ["leftAt"],
  },
);

export type MeetingParticipant = z.infer<typeof meetingParticipantSchema>;
