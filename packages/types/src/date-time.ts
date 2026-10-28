import * as z from "zod";

export const timestampSchema = z.iso.datetime({ offset: true });
export const dateSchema = z.iso.date();

export type Timestamp = z.infer<typeof timestampSchema>;
export type DateOnly = z.infer<typeof dateSchema>;
