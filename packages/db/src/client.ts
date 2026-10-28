import {
  CamelCasePlugin,
  Kysely,
  PostgresDialect,
  type LogConfig,
} from "kysely";
import { Pool, type PoolConfig } from "pg";
import type { DB } from "./generated/database.js";

export interface DatabaseClientOptions {
  connectionString: string;
  pool?: Omit<PoolConfig, "connectionString">;
  log?: LogConfig;
}

export function createDatabase(options: DatabaseClientOptions): Kysely<DB> {
  if (options.connectionString.trim().length === 0) {
    throw new TypeError("Database connectionString must not be empty");
  }

  return new Kysely<DB>({
    dialect: new PostgresDialect({
      pool: new Pool({ ...options.pool, connectionString: options.connectionString }),
    }),
    plugins: [new CamelCasePlugin()],
    ...(options.log === undefined ? {} : { log: options.log }),
  });
}
