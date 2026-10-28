import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { probabilitySchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const speakerIdentificationSourceSchema = z.enum([
  "anonymous",
  "participant_map",
  "user_map",
  "voice_match",
]);
export type SpeakerIdentificationSource = z.infer<typeof speakerIdentificationSourceSchema>;

export const speakerSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  userId: uuidSchema.nullable(),
  label: z.string().trim().min(1).max(100),
  displayName: z.string().max(255).nullable(),
  confidence: probabilitySchema.nullable(),
  identificationSource: speakerIdentificationSourceSchema,
  createdAt: timestampSchema,
  updatedAt: timestampSchema,
});

export type Speaker = z.infer<typeof speakerSchema>;
