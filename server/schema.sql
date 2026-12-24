CREATE TABLE IF NOT EXISTS phrases (
  id TEXT PRIMARY KEY, message TEXT NOT NULL, target TEXT NOT NULL, language TEXT, translation TEXT, why TEXT, version TEXT,
  seen INTEGER NOT NULL DEFAULT 1, last_day TEXT, done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS samples (
  id TEXT PRIMARY KEY, message TEXT NOT NULL, target TEXT NOT NULL, language TEXT, translation TEXT, why TEXT, version TEXT, seen INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS todo ON phrases (done, seen);
