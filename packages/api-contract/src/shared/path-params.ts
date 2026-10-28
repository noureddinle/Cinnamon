import * as z from "zod";
import { uuidSchema } from "@software/types";

export const idPathSchema = z.object({ id: uuidSchema });
export const workspacePathSchema = z.object({ workspaceId: uuidSchema });
export const workspaceEntityPathSchema = z.object({ workspaceId: uuidSchema, id: uuidSchema });
export const meetingPathSchema = z.object({ meetingId: uuidSchema });
export const workspaceMeetingPathSchema = z.object({ workspaceId: uuidSchema, meetingId: uuidSchema });
