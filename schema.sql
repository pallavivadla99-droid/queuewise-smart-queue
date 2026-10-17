-- QueueWise schema. app.py also applies safe migrations to an existing database.
CREATE TABLE IF NOT EXISTS tokens (
 id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL UNIQUE,
 sequence INTEGER NOT NULL, name TEXT NOT NULL, service TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'Waiting' CHECK(status IN ('Waiting','Serving','Completed','Cancelled')),
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 location_id INTEGER, location_name TEXT
);
CREATE INDEX IF NOT EXISTS idx_service_status ON tokens(service,status);
CREATE INDEX IF NOT EXISTS idx_location_service_status ON tokens(location_id,service,status);
CREATE TABLE IF NOT EXISTS locations (
 id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 category TEXT NOT NULL, area TEXT NOT NULL, address TEXT NOT NULL,
 phone TEXT NOT NULL DEFAULT '', source_url TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1
);
