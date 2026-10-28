import type * as z from "zod";

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
export type RequestFormat = "json" | "multipart" | "none";
export type AuthMode = "public" | "session" | "workspace" | "internal" | "realtime-token";

export type ErrorMap = Readonly<Record<number, z.ZodType>>;

export interface EndpointContract {
  method: HttpMethod;
  path: string;
  auth: AuthMode;
  requestFormat?: RequestFormat;
  fileField?: string;
  params?: z.ZodType;
  query?: z.ZodType;
  body?: z.ZodType;
  response: z.ZodType;
  errors?: ErrorMap;
}

export function defineEndpoint<const T extends EndpointContract>(contract: T): T {
  return contract;
}

export type InferParams<T extends EndpointContract> = T["params"] extends z.ZodType
  ? z.infer<T["params"]>
  : never;
export type InferQuery<T extends EndpointContract> = T["query"] extends z.ZodType
  ? z.infer<T["query"]>
  : never;
export type InferBody<T extends EndpointContract> = T["body"] extends z.ZodType
  ? z.infer<T["body"]>
  : never;
export type InferResponse<T extends EndpointContract> = z.infer<T["response"]>;
