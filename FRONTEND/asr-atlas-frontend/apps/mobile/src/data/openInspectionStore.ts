import * as SQLite from "expo-sqlite";
import { SqliteInspectionStore, type SqliteAdapter, type SqliteValue } from "./inspectionStore";

export async function openInspectionStore(): Promise<SqliteInspectionStore> {
  const database = await SQLite.openDatabaseAsync("asr-atlas-inspections.db");
  const adapter: SqliteAdapter = {
    execAsync: (sql) => database.execAsync(sql),
    runAsync: async (sql: string, ...params: SqliteValue[]) => {
      const result = await database.runAsync(sql, ...params);
      return { changes: result.changes };
    },
    getAllAsync: <T>(sql: string, ...params: SqliteValue[]) =>
      database.getAllAsync<T>(sql, ...params),
  };
  const store = new SqliteInspectionStore(adapter);
  await store.initialize();
  return store;
}
