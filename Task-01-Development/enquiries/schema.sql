CREATE TABLE IF NOT EXISTS enquiries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    reference   TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    company     TEXT NOT NULL,
    service     TEXT NOT NULL,
    message     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'Pending'
                CHECK (status IN ('Pending', 'In Progress', 'Completed')),
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_enquiries_status ON enquiries (status, created_at);

-- One current reply per enquiry. Nothing is ever sent automatically.
CREATE TABLE IF NOT EXISTS replies (
    enquiry_id  INTEGER PRIMARY KEY REFERENCES enquiries (id) ON DELETE CASCADE,
    body        TEXT NOT NULL,
    state       TEXT NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'approved')),
    source      TEXT NOT NULL,
    edited      INTEGER NOT NULL DEFAULT 0,
    updated_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    enquiry_id  INTEGER NOT NULL REFERENCES enquiries (id) ON DELETE CASCADE,
    detail      TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);

-- Used for rate limiting. Holds a keyed hash, never a raw IP address.
CREATE TABLE IF NOT EXISTS attempts (
    bucket  TEXT NOT NULL,
    at      REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attempts ON attempts (bucket, at);
