import * as z from "zod";
import { timestampSchema } from "./date-time.js";
import { sha256HexSchema } from "./hash.js";
import { jsonObjectSchema } from "./json.js";
import { nonNegativeBigIntStringSchema } from "./number.js";
import { uuidSchema } from "./uuid.js";

export const meetingAssetTypeSchema = z.enum([
  "audio",
  "video",
  "attachment",
  "export",
  "other",
]);
export type MeetingAssetType = z.infer<typeof meetingAssetTypeSchema>;

export const meetingAssetSchema = z.object({
  id: uuidSchema,
  meetingId: uuidSchema,
  uploadedByUserId: uuidSchema.nullable(),
  assetType: meetingAssetTypeSchema,
  storageUri: z.string().trim().min(1),
  contentType: z.string().max(255).nullable(),
  sizeBytes: nonNegativeBigIntStringSchema.nullable(),
  checksumSha256: sha256HexSchema.nullable(),
  metadata: jsonObjectSchema,
  createdAt: timestampSchema,
});

export type MeetingAsset = z.infer<typeof meetingAssetSchema>;
