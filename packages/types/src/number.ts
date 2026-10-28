import * as z from "zod";

export const decimalStringSchema = z.string().regex(/^-?\d+(?:\.\d+)?$/);

export const nonNegativeDecimalStringSchema = decimalStringSchema.refine(
  (value) => !value.startsWith("-"),
  "Expected a non-negative decimal string",
);

export const nonNegativeBigIntStringSchema = z.string().regex(/^\d+$/);

export const probabilitySchema = z.number().finite().min(0).max(1);
export const similarityScoreSchema = z.number().finite().min(-1).max(1);

export const secondsSchema = z.number().finite().nonnegative();
export const positiveSecondsSchema = z.number().finite().positive();

export const tokenCountSchema = z.number().int().nonnegative();
export const positiveTokenCountSchema = z.number().int().positive();

export type DecimalString = z.infer<typeof decimalStringSchema>;
export type NonNegativeDecimalString = z.infer<typeof nonNegativeDecimalStringSchema>;
export type NonNegativeBigIntString = z.infer<typeof nonNegativeBigIntStringSchema>;
