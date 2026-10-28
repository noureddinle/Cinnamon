import * as z from "zod";

export const sha256HexSchema = z.string().regex(/^[a-fA-F0-9]{64}$/);
export const base64Schema = z.base64();

export type Sha256Hex = z.infer<typeof sha256HexSchema>;
export type Base64 = z.infer<typeof base64Schema>;
