-- Optional FTS5 migration. Apply only when SQLite is compiled with FTS5.
-- FTS is a rebuildable search index, never the original memory store.
CREATE VIRTUAL TABLE IF NOT EXISTS message_fts USING fts5(
  body_text_private,
  content='message',
  content_rowid='rowid',
  tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS message_fts_ai
AFTER INSERT ON message
BEGIN
  INSERT INTO message_fts(rowid, body_text_private)
  VALUES (new.rowid, new.body_text_private);
END;

-- Rebuild after importing existing messages into a new DB:
-- INSERT INTO message_fts(message_fts) VALUES('rebuild');
