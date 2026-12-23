// Runs server/worker.js on 127.0.0.1 with an in-memory SQLite database in place of Cloudflare D1. Only for tests.
import http from "node:http"; import fs from "node:fs"; import { DatabaseSync } from "node:sqlite";
import worker from "../server/worker.js";
const db = new DatabaseSync(":memory:"); db.exec(fs.readFileSync(new URL("../server/schema.sql", import.meta.url), "utf8"));
const st = (sql, args = []) => ({ bind: (...a) => st(sql, a), first: async () => db.prepare(sql).get(...args), all: async () => ({ results: db.prepare(sql).all(...args) }), run: () => db.prepare(sql).run(...args) });
let calls = 0;
const env = { ADMIN_TOKEN: "test-only", DB: { prepare: (s) => st(s), batch: async (l) => l.map((x) => x.run()) }, LIMIT: { limit: async () => ({ success: ++calls <= 12 }) } };
const s = http.createServer(async (q, r) => {
  const parts = []; for await (const c of q) parts.push(c);
  const a = await worker.fetch(new Request("http://x" + q.url, { method: q.method, headers: q.headers, body: q.method === "GET" ? undefined : Buffer.concat(parts) }), env);
  r.writeHead(a.status, { "content-type": "application/json" }); r.end(await a.text());
});
s.listen(0, "127.0.0.1", () => console.log(s.address().port));
