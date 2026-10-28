import * as z from "zod";

export const cursorSchema = z.string().trim().min(1).max(2048);

export const cursorPaginationQuerySchema = z.object({
  cursor: cursorSchema.optional(),
  limit: z.coerce.number().int().min(1).max(100).default(25),
});
export type CursorPaginationQuery = z.infer<typeof cursorPaginationQuerySchema>;

export const cursorPageInfoSchema = z.object({
  nextCursor: cursorSchema.nullable(),
  hasMore: z.boolean(),
});
export type CursorPageInfo = z.infer<typeof cursorPageInfoSchema>;

export function cursorPageSchema<T extends z.ZodType>(itemSchema: T) {
  return z.object({
    items: z.array(itemSchema),
    page: cursorPageInfoSchema,
  });
}
