import { defineConfig } from "kysely-codegen";

export default defineConfig({
  camelCase: true,
  defaultSchemas: ["public"],
  dialect: "postgres",
  excludePattern: "public.kysely_*",
  numericParser: "string",
  outFile: "./src/generated/database.ts",
  singularize: true,
  typeOnlyImports: true,
  url: "env(DATABASE_URL)",
});
