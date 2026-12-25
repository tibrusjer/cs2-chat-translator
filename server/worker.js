// Receives phrases from CS2 Chat Translator. Cloudflare Worker + D1 database; see README.md.
// Stores no IP addresses and nothing about the sender.
const MAX_BYTES = 200_000, MAX_ITEMS = 50, MAX_ROWS = 200_000, MAX_SAMPLES = 500_000;
const LIMITS = { message: 200, target: 60, language: 60, translation: 400, why: 120 };

const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

function cleaned(item) {
  const out = {};
  for (const [key, max] of Object.entries(LIMITS)) {
    const value = item?.[key];
    if (typeof value !== "string" || value.length > max) return null;
    out[key] = value.replace(/[\u0000-\u001f\u007f]/g, " ").trim();
  }
  return out.message && out.target ? out : null;
}

async function isAdmin(request, env) {
  const digest = async (t) => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)));
  if (!env.ADMIN_TOKEN) return false;
  const [a, b] = await Promise.all([digest(request.headers.get("authorization") ?? ""), digest("Bearer " + env.ADMIN_TOKEN)]);
  return a.every((x, i) => x === b[i]);
}

async function body(request) {
  const text = await request.text();
  if (text.length > MAX_BYTES) return null;
  try { return JSON.parse(text); } catch { return null; }
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url), route = request.method + " " + pathname;

    if (route === "POST /report") {
      if (Number(request.headers.get("content-length") ?? 0) > MAX_BYTES) return reply(413, { error: "too large" });
      if (env.LIMIT && !(await env.LIMIT.limit({ key: request.headers.get("cf-connecting-ip") ?? "" })).success) return reply(429, { error: "slow down" });
      const data = await body(request);
      if (!Array.isArray(data?.items) || data.items.length > MAX_ITEMS) return reply(400, { error: "bad report" });
      const items = data.items.map(cleaned).filter(Boolean), day = new Date().toISOString().slice(0, 10);
      const { n } = await env.DB.prepare("SELECT COALESCE(MAX(rowid), 0) AS n FROM phrases").first();
      if (n >= MAX_ROWS) return reply(503, { error: "full" });
      if (items.length) {
        const add = env.DB.prepare(`INSERT INTO phrases (id, message, target, language, translation, why, version, seen, last_day) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
          ON CONFLICT (id) DO UPDATE SET seen = seen + 1, last_day = excluded.last_day`);
        const version = String(data.version ?? "").slice(0, 20);
        await env.DB.batch(items.map((i) => add.bind(i.target + "\n" + i.message.toLowerCase(), i.message, i.target, i.language, i.translation, i.why, version, day)));
      }
      return reply(200, { saved: items.length });
    }

    if (route === "POST /samples") {  // chat for training, from users who agreed to that; no day is kept
      if (Number(request.headers.get("content-length") ?? 0) > MAX_BYTES) return reply(413, { error: "too large" });
      if (env.LIMIT && !(await env.LIMIT.limit({ key: request.headers.get("cf-connecting-ip") ?? "" })).success) return reply(429, { error: "slow down" });
      const data = await body(request);
      if (!Array.isArray(data?.items) || data.items.length > MAX_ITEMS) return reply(400, { error: "bad samples" });
      const items = data.items.map(cleaned).filter(Boolean);
      const { n } = await env.DB.prepare("SELECT COALESCE(MAX(rowid), 0) AS n FROM samples").first();
      if (n >= MAX_SAMPLES) return reply(503, { error: "full" });
      if (items.length) {
        const add = env.DB.prepare(`INSERT INTO samples (id, message, target, language, translation, why, version, seen) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
          ON CONFLICT (id) DO UPDATE SET seen = seen + 1, language = CASE WHEN language = '?' AND excluded.language <> '?' THEN excluded.language ELSE language END, translation = CASE WHEN excluded.translation <> '' THEN excluded.translation ELSE translation END, why = CASE WHEN excluded.translation <> '' THEN excluded.why ELSE why END`);
        const version = String(data.version ?? "").slice(0, 20);
        await env.DB.batch(items.map((i) => add.bind(i.target + "\n" + i.message.toLowerCase(), i.message, i.target, i.language, i.translation, i.why, version)));
      }
      return reply(200, { saved: items.length });
    }

    if (route === "GET /samples") {
      if (!(await isAdmin(request, env))) return reply(401, { error: "wrong token" });
      const after = Number(new URL(request.url).searchParams.get("after")) || 0;
      const { results } = await env.DB.prepare("SELECT rowid AS n, message, target, language, translation, why, seen FROM samples WHERE rowid > ? ORDER BY rowid LIMIT 2000").bind(after).all();
      return reply(200, results);
    }

    if (route === "GET /phrases" || route === "POST /done") {
      if (!(await isAdmin(request, env))) return reply(401, { error: "wrong token" });
      if (request.method === "GET") {
        const { results } = await env.DB.prepare("SELECT id, message, target, language, translation, why, seen FROM phrases WHERE done = 0 ORDER BY seen DESC, last_day DESC LIMIT 2000").all();
        return reply(200, results);
      }
      const ids = (await body(request))?.ids;
      if (!Array.isArray(ids) || !ids.every((i) => typeof i === "string")) return reply(400, { error: "bad ids" });
      if (ids.length) await env.DB.batch(ids.map((i) => env.DB.prepare("UPDATE phrases SET done = 1 WHERE id = ?").bind(i)));
      return reply(200, { done: ids.length });
    }
    return reply(404, { error: "not found" });
  },
};
