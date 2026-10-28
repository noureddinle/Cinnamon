import * as z from "zod";

export const embeddingVectorSchema = z.array(z.number().finite()).length(1024);
export type EmbeddingVector = z.infer<typeof embeddingVectorSchema>;
