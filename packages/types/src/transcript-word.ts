import * as z from "zod";
import { probabilitySchema, secondsSchema } from "./number.js";

export const transcriptWordSchema = z.object({
  text: z.string(),
  start: secondsSchema,
  end: secondsSchema,
  probability: probabilitySchema.nullable(),
}).refine(
  (value) => value.end >= value.start,
  {
    message: "end must be greater than or equal to start",
    path: ["end"],
  },
);

export type TranscriptWord = z.infer<typeof transcriptWordSchema>;
