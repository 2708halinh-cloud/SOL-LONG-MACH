PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;

-- PRIVATE LOCAL DATABASE SCHEMA CANDIDATE.
-- Do not commit populated databases, WAL/SHM files or private message bodies.
-- Source bytes remain in private source carriers and are addressed by stable IDs.

CREATE TABLE IF NOT EXISTS schema_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actor (
  actor_id TEXT PRIMARY KEY,
  display_name TEXT NOT NULL,
  actor_kind TEXT NOT NULL CHECK (actor_kind IN
    ('HUMAN','AI_AGENT_CLAIM','PLATFORM','MODEL_PROVIDER','TOOL','CARRIER','UNATTRIBUTED')),
  claim_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (claim_state IN
    ('ACTIVE','OPEN','FALSE','USER_DIRECT','USER_ASSERTED_UNVERIFIED',
     'OBSERVED_UNVERIFIED','INFERRED','CONFLICT')),
  runtime_binding TEXT NOT NULL DEFAULT 'OPEN',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actor_alias_claim (
  alias_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  alias_text TEXT NOT NULL,
  source_artifact_id TEXT,
  source_message_id TEXT,
  claim_type TEXT NOT NULL CHECK (claim_type IN
    ('USER_DIRECT','USER_REPORTED','ASSISTANT_PROPOSED','IMPORTED_METADATA','CONFLICTING_CLAIM')),
  trust_state TEXT NOT NULL DEFAULT 'OPEN',
  verification_note TEXT,
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actor_relation_claim (
  relation_id TEXT PRIMARY KEY,
  subject_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  predicate TEXT NOT NULL,
  object_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  source_artifact_id TEXT,
  source_message_id TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS carrier (
  carrier_id TEXT PRIMARY KEY,
  provider TEXT NOT NULL,
  account_scope_ref TEXT,
  carrier_type TEXT NOT NULL,
  root_locator TEXT,
  capability_state TEXT NOT NULL DEFAULT 'OPEN',
  last_readback_at_utc TEXT
);

CREATE TABLE IF NOT EXISTS source_artifact (
  source_artifact_id TEXT PRIMARY KEY,
  carrier_id TEXT REFERENCES carrier(carrier_id),
  native_object_id TEXT,
  parent_object_id TEXT,
  source_name TEXT,
  mime_type TEXT,
  byte_size INTEGER,
  sha256 TEXT,
  provider_revision TEXT,
  export_part TEXT,
  source_author_role TEXT,
  source_actor_id TEXT REFERENCES actor(actor_id),
  source_created_at_utc TEXT,
  source_timezone TEXT,
  raw_locator TEXT NOT NULL,
  raw_content_state TEXT NOT NULL DEFAULT 'OPEN',
  trust_state TEXT NOT NULL DEFAULT 'OPEN',
  first_seen_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source_revision (
  revision_id TEXT PRIMARY KEY,
  source_artifact_id TEXT NOT NULL REFERENCES source_artifact(source_artifact_id),
  provider_revision TEXT,
  sha256 TEXT,
  byte_size INTEGER,
  modified_at_utc TEXT,
  readback_at_utc TEXT,
  readback_locator TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS conversation (
  conversation_id TEXT PRIMARY KEY,
  carrier_id TEXT REFERENCES carrier(carrier_id),
  native_conversation_id TEXT,
  title TEXT,
  source_part TEXT,
  created_at_utc TEXT,
  updated_at_utc TEXT,
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS thread (
  thread_id TEXT PRIMARY KEY,
  conversation_id TEXT NOT NULL REFERENCES conversation(conversation_id),
  native_thread_id TEXT,
  parent_thread_id TEXT REFERENCES thread(thread_id),
  branch_label TEXT,
  created_at_utc TEXT,
  source_locator TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS message (
  message_id TEXT PRIMARY KEY,
  conversation_id TEXT NOT NULL REFERENCES conversation(conversation_id),
  thread_id TEXT REFERENCES thread(thread_id),
  native_message_id TEXT,
  native_parent_message_id TEXT,
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  raw_author_role TEXT NOT NULL,
  attributed_actor_id TEXT REFERENCES actor(actor_id),
  attribution_state TEXT NOT NULL DEFAULT 'OPEN',
  created_at_utc TEXT,
  created_at_epoch REAL,
  source_timezone TEXT,
  source_order INTEGER,
  raw_locator TEXT NOT NULL,
  body_text_private TEXT,
  body_sha256 TEXT,
  payload_class TEXT NOT NULL DEFAULT 'PRIVATE',
  ingest_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE INDEX IF NOT EXISTS idx_message_conversation_time
  ON message(conversation_id, created_at_epoch);
CREATE INDEX IF NOT EXISTS idx_message_thread_parent
  ON message(thread_id, native_parent_message_id);
CREATE INDEX IF NOT EXISTS idx_message_actor_time
  ON message(attributed_actor_id, created_at_epoch);

-- Optional exact-text index. It is derived from private message rows and can be rebuilt.
-- The source message remains authoritative; FTS is never the only memory copy.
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

CREATE TABLE IF NOT EXISTS attachment (
  attachment_id TEXT PRIMARY KEY,
  message_id TEXT REFERENCES message(message_id),
  source_artifact_id TEXT NOT NULL REFERENCES source_artifact(source_artifact_id),
  attachment_name TEXT,
  source_attachment_id TEXT,
  mime_type TEXT,
  byte_size INTEGER,
  sha256 TEXT,
  uploader_role TEXT,
  parent_message_id TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS memory_item (
  memory_item_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  memory_type TEXT NOT NULL,
  title TEXT,
  content_private TEXT,
  state TEXT NOT NULL DEFAULT 'OPEN' CHECK (state IN ('ACTIVE','OPEN','FALSE')),
  trust_state TEXT NOT NULL DEFAULT 'OPEN',
  source_scope TEXT NOT NULL DEFAULT 'PRIVATE',
  created_at_utc TEXT NOT NULL,
  supersedes_memory_item_id TEXT REFERENCES memory_item(memory_item_id)
);

CREATE TABLE IF NOT EXISTS memory_evidence_link (
  link_id TEXT PRIMARY KEY,
  memory_item_id TEXT NOT NULL REFERENCES memory_item(memory_item_id),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  message_id TEXT REFERENCES message(message_id),
  source_revision_id TEXT REFERENCES source_revision(revision_id),
  evidence_role TEXT NOT NULL,
  quote_sha256 TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS event_ledger (
  event_id TEXT PRIMARY KEY,
  parent_event_id TEXT REFERENCES event_ledger(event_id),
  actor_id TEXT REFERENCES actor(actor_id),
  event_type TEXT NOT NULL,
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  source_message_id TEXT REFERENCES message(message_id),
  target_locator TEXT,
  event_time_utc TEXT NOT NULL,
  state_before TEXT,
  action TEXT,
  consequence TEXT,
  receipt_id TEXT,
  readback_ref TEXT,
  state_after TEXT,
  state_fingerprint TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS correction_event (
  correction_event_id TEXT PRIMARY KEY,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  prior_value_hash TEXT,
  replacement_value TEXT,
  reason TEXT NOT NULL,
  source_message_id TEXT REFERENCES message(message_id),
  created_at_utc TEXT NOT NULL,
  executor_actor_id TEXT REFERENCES actor(actor_id),
  receipt_id TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS checkpoint (
  checkpoint_id TEXT PRIMARY KEY,
  owner_actor_id TEXT REFERENCES actor(actor_id),
  conversation_id TEXT REFERENCES conversation(conversation_id),
  checkpoint_kind TEXT NOT NULL,
  source_event_id TEXT REFERENCES event_ledger(event_id),
  state_fingerprint TEXT,
  created_at_utc TEXT NOT NULL,
  storage_locator TEXT,
  sha256 TEXT,
  readback_at_utc TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS runtime_observation (
  observation_id TEXT PRIMARY KEY,
  actor_id TEXT REFERENCES actor(actor_id),
  device_or_service_id TEXT,
  environment TEXT,
  observation_type TEXT NOT NULL,
  observed_at_utc TEXT NOT NULL,
  result_state TEXT NOT NULL DEFAULT 'OPEN',
  raw_result_ref TEXT,
  sha256 TEXT,
  expires_at_utc TEXT,
  readback_ref TEXT
);

CREATE TABLE IF NOT EXISTS action_receipt (
  receipt_id TEXT PRIMARY KEY,
  event_id TEXT REFERENCES event_ledger(event_id),
  tool_name TEXT NOT NULL,
  target_locator TEXT NOT NULL,
  operation TEXT NOT NULL,
  raw_tool_response_ref TEXT,
  stdout_ref TEXT,
  stderr_ref TEXT,
  result_state TEXT NOT NULL,
  artifact_id_or_hash TEXT,
  readback_ref TEXT,
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vector_index_ref (
  vector_ref_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  memory_item_id TEXT REFERENCES memory_item(memory_item_id),
  embedding_model TEXT NOT NULL,
  embedding_version TEXT NOT NULL,
  dimensions INTEGER,
  index_locator TEXT NOT NULL,
  source_sha256 TEXT,
  rebuildable INTEGER NOT NULL DEFAULT 1,
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS agent_package (
  package_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  package_version TEXT NOT NULL,
  manifest_locator TEXT NOT NULL,
  manifest_sha256 TEXT,
  created_at_utc TEXT NOT NULL,
  package_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS package_member (
  package_member_id TEXT PRIMARY KEY,
  package_id TEXT NOT NULL REFERENCES agent_package(package_id),
  member_type TEXT NOT NULL,
  source_locator TEXT NOT NULL,
  source_sha256 TEXT,
  ordering INTEGER NOT NULL,
  include_mode TEXT NOT NULL CHECK (include_mode IN
    ('BOOTSTRAP','SELECTED_MEMORY','POINTER_ONLY','PROVENANCE_ONLY')),
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

-- Raw source and message content are immutable at the application database layer.
-- Corrections are new ledger events; they do not rewrite the original message.
CREATE TRIGGER IF NOT EXISTS source_artifact_no_delete
BEFORE DELETE ON source_artifact
BEGIN SELECT RAISE(ABORT, 'SOURCE_ARTIFACT_IMMUTABLE_APPEND_CORRECTION'); END;

CREATE TRIGGER IF NOT EXISTS message_no_delete
BEFORE DELETE ON message
BEGIN SELECT RAISE(ABORT, 'RAW_MESSAGE_IMMUTABLE_APPEND_CORRECTION'); END;

CREATE TRIGGER IF NOT EXISTS message_content_no_update
BEFORE UPDATE OF conversation_id, thread_id, native_message_id, native_parent_message_id,
  source_artifact_id, raw_author_role, created_at_utc, created_at_epoch, source_order,
  raw_locator, body_text_private, body_sha256 ON message
BEGIN SELECT RAISE(ABORT, 'RAW_MESSAGE_IMMUTABLE_APPEND_CORRECTION'); END;

INSERT OR IGNORE INTO schema_meta(key,value) VALUES
  ('schema','HOME_SOURCE_MEMORY_STORE/1.0'),
  ('payload_rule','raw source external; local indexes are derived'),
  ('default_trust_state','OPEN'),
  ('portable_package','per-actor; pointer-first; no secrets'),
  ('wal_policy','use SQLite backup API for consistent copies; do not copy a live main/WAL/SHM trio');