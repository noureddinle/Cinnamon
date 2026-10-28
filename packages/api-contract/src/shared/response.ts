import * as z from "zod";

export const acknowledgementSchema = z.object({ ok: z.literal(true) });
export type Acknowledgement = z.infer<typeof acknowledgementSchema>;
