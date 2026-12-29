PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- Source bytes remain in their source/expost carriers; this database stores
-- source pointers, actor attribution, derived indexes and execution receipts.

CREATE TABLE IF NOT EXISTS actors (
  actor_id TEXT PRIMARY KEY,
  display_label TEXT NOT NULL,
  actor_kind TEXT NOT NULL,
  trust_state TEXT NOT NULL CHECK (trust_state IN
    ('USER_DIRECT','USER_ASSERTED_UNVERIFIED','OBSERVED_UNVERIFIED','INFERRED','CONFLICT','VERIFIED_BY_CROSS_SOURCE')),
  created_event_id TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS actor_aliases (
  alias_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  alias_text TEXT NOT NULL,
  source_ref TEXT,
  resolution_state TEXT NOT NULL CHECK (resolution_state IN
    ('USER_DIRECT','USER_ASSERTED_UNVERIFIED','OPEN(0)','CONFLICT','VERIFIED_BY_CROSS_SOURCE')),
  resolved_at TEXT,
  UNIQUE(alias_text, actor_id)
);

CREATE TABLE IF NOT EXISTS source_artifacts (
  artifact_id TEXT PRIMARY KEY,
  provider TEXT NOT NULL,
  account_ref TEXT,
  container_ref TEXT,
  object_id TEXT,
  canonical_uri TEXT,
  source_path TEXT,
  source_kind TEXT NOT NULL CHECK (source_kind IN
    ('RAW','DERIVED_READABLE','INDEX','INTERPRETATION','RUNTIME','EVIDENCE','CONTROL')),
  revision TEXT,
  byte_size INTEGER,
  raw_sha256 TEXT,
  created_at TEXT,
  modified_at TEXT,
  trust_state TEXT NOT NULL,
  raw_readback_ref TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS conversations (
  conversation_id TEXT PRIMARY KEY,
  actor_scope TEXT NOT NULL,
  source_artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  platform TEXT,
  account_ref TEXT,
  thread_root_id TEXT,
  created_at TEXT,
  exported_at TEXT,
  branch_state TEXT,
  completeness_state TEXT NOT NULL DEFAULT 'OPEN(0)'
);

CREATE TABLE IF NOT EXISTS raw_messages (
  message_id TEXT PRIMARY KEY,
  conversation_id TEXT NOT NULL REFERENCES conversations(conversation_id),
  parent_message_id TEXT,
  source_artifact_id TEXT NOT NULL REFERENCES source_artifacts(artifact_id),
  actor_id TEXT REFERENCES actors(actor_id),
  original_role TEXT NOT NULL,
  original_author_label TEXT,
  source_line INTEGER,
  import_order INTEGER,
  created_at_raw TEXT,
  timezone TEXT,
  content_raw TEXT NOT NULL,
  content_sha256 TEXT,
  actor_attribution_state TEXT NOT NULL CHECK (actor_attribution_state IN
    ('DIRECT','USER_ASSERTED_UNVERIFIED','INFERRED','OPEN(0)','CONFLICT','VERIFIED_BY_CROSS_SOURCE')),
  branch_id TEXT,
  raw_preserved INTEGER NOT NULL DEFAULT 1 CHECK (raw_preserved = 1)
);

CREATE INDEX IF NOT EXISTS ix_raw_messages_conversation_order
  ON raw_messages(conversation_id, import_order);
CREATE INDEX IF NOT EXISTS ix_raw_messages_actor_time
  ON raw_messages(actor_id, created_at_raw);
CREATE INDEX IF NOT EXISTS ix_raw_messages_parent
  ON raw_messages(parent_message_id);

CREATE TABLE IF NOT EXISTS actor_relations (
  relation_id TEXT PRIMARY KEY,
  from_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  relation_type TEXT NOT NULL,
  to_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  source_message_id TEXT REFERENCES raw_messages(message_id),
  trust_state TEXT NOT NULL,
  valid_from TEXT,
  valid_to TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS source_conflicts (
  conflict_id TEXT PRIMARY KEY,
  subject_key TEXT NOT NULL,
  claim_a TEXT NOT NULL,
  claim_a_source TEXT,
  claim_b TEXT NOT NULL,
  claim_b_source TEXT,
  state TEXT NOT NULL DEFAULT 'OPEN(0)',
  resolution_event_id TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory_items (
  memory_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  memory_kind TEXT NOT NULL,
  derived_text TEXT NOT NULL,
  source_message_id TEXT REFERENCES raw_messages(message_id),
  source_artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  derivation_method TEXT NOT NULL,
  model_or_tool_ref TEXT,
  created_at TEXT NOT NULL,
  trust_state TEXT NOT NULL,
  supersedes_memory_id TEXT REFERENCES memory_items(memory_id),
  status TEXT NOT NULL DEFAULT 'OPEN(0)'
);

CREATE TABLE IF NOT EXISTS embedding_refs (
  embedding_id TEXT PRIMARY KEY,
  memory_id TEXT NOT NULL REFERENCES memory_items(memory_id),
  vector_store TEXT NOT NULL,
  vector_object_id TEXT NOT NULL,
  model_name TEXT NOT NULL,
  model_revision TEXT,
  dimensions INTEGER,
  distance_metric TEXT,
  vector_sha256 TEXT,
  indexed_at TEXT,
  status TEXT NOT NULL DEFAULT 'OPEN(0)'
);

CREATE TABLE IF NOT EXISTS events (
  event_id TEXT PRIMARY KEY,
  actor_id TEXT REFERENCES actors(actor_id),
  event_type TEXT NOT NULL,
  source_message_id TEXT REFERENCES raw_messages(message_id),
  source_artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  parent_event_id TEXT REFERENCES events(event_id),
  target_ref TEXT,
  occurred_at TEXT NOT NULL,
  timezone TEXT,
  action TEXT,
  consequence TEXT,
  state_before TEXT,
  state_after TEXT,
  trust_state TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stamps (
  stamp_id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL REFERENCES events(event_id),
  stamp_family TEXT NOT NULL CHECK (stamp_family IN
    ('STAMP_OLD','STAMP_LIVE','STAMP_BETA','ALPHA','BETA','GAMMA','DELTA','THETA')),
  coordinate TEXT,
  observed_or_candidate TEXT NOT NULL CHECK (observed_or_candidate IN ('OBSERVED','CANDIDATE','HISTORICAL')),
  source_ref TEXT,
  recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checkpoints (
  checkpoint_id TEXT PRIMARY KEY,
  actor_id TEXT REFERENCES actors(actor_id),
  event_id TEXT REFERENCES events(event_id),
  before_ref TEXT,
  during_ref TEXT,
  after_ref TEXT,
  state_payload_ref TEXT,
  raw_state_proof_ref TEXT,
  snapshot_only INTEGER NOT NULL DEFAULT 0 CHECK (snapshot_only IN (0,1)),
  trust_state TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_runs (
  tool_call_id TEXT PRIMARY KEY,
  actor_id TEXT REFERENCES actors(actor_id),
  tool_name TEXT NOT NULL,
  account_ref TEXT,
  target_ref TEXT,
  arguments_redacted TEXT,
  raw_tool_response TEXT,
  stdout TEXT,
  stderr TEXT,
  exit_code INTEGER,
  called_at TEXT NOT NULL,
  finished_at TEXT,
  result_state TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS receipts (
  receipt_id TEXT PRIMARY KEY,
  event_id TEXT REFERENCES events(event_id),
  tool_call_id TEXT REFERENCES tool_runs(tool_call_id),
  artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  operation TEXT NOT NULL,
  target_ref TEXT NOT NULL,
  raw_response_ref TEXT,
  artifact_sha256 TEXT,
  readback_ref TEXT,
  persists_after_new_session TEXT NOT NULL DEFAULT 'OPEN(0)',
  created_at TEXT NOT NULL,
  trust_state TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory_packs (
  pack_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  manifest_artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  target_project_ref TEXT,
  build_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  pack_sha256 TEXT,
  loader_version TEXT,
  built_at TEXT,
  last_readback_at TEXT
);

CREATE TABLE IF NOT EXISTS pack_members (
  pack_id TEXT NOT NULL REFERENCES memory_packs(pack_id),
  artifact_id TEXT NOT NULL REFERENCES source_artifacts(artifact_id),
  inclusion_role TEXT NOT NULL,
  PRIMARY KEY(pack_id, artifact_id)
);

CREATE TABLE IF NOT EXISTS device_component_inventory (
  component_id TEXT PRIMARY KEY,
  device_id TEXT NOT NULL,
  exact_path_or_package_id TEXT,
  publisher TEXT,
  version TEXT,
  category TEXT,
  owner_scope TEXT,
  dependency_scope TEXT,
  observed_state TEXT NOT NULL,
  sha256 TEXT,
  removal_decision TEXT NOT NULL DEFAULT 'OPEN(0)',
  before_readback_ref TEXT,
  after_readback_ref TEXT
);

-- Raw source events and their source provenance must never be edited or deleted.
CREATE TRIGGER IF NOT EXISTS trg_raw_messages_no_update
BEFORE UPDATE ON raw_messages
BEGIN
  SELECT RAISE(ABORT, 'raw_messages are append-only; add a correction event instead');
END;

CREATE TRIGGER IF NOT EXISTS trg_raw_messages_no_delete
BEFORE DELETE ON raw_messages
BEGIN
  SELECT RAISE(ABORT, 'raw_messages are append-only; deletion is prohibited');
END;

CREATE TRIGGER IF NOT EXISTS trg_source_artifacts_no_update
BEFORE UPDATE ON source_artifacts
BEGIN
  SELECT RAISE(ABORT, 'source_artifacts are append-only; add a new revision record instead');
END;

CREATE TRIGGER IF NOT EXISTS trg_source_artifacts_no_delete
BEFORE DELETE ON source_artifacts
BEGIN
  SELECT RAISE(ABORT, 'source_artifacts are append-only; deletion is prohibited');
END;

CREATE TRIGGER IF NOT EXISTS trg_events_no_update
BEFORE UPDATE ON events
BEGIN
  SELECT RAISE(ABORT, 'events are append-only; append a correction event');
END;

CREATE TRIGGER IF NOT EXISTS trg_events_no_delete
BEFORE DELETE ON events
BEGIN
  SELECT RAISE(ABORT, 'events are append-only; deletion is prohibited');
END;

-- No secret or raw-biometric value columns are defined in this schema.



-- Two-class storage contract: no third bulk data class.
CREATE TABLE IF NOT EXISTS storage_classes (
  storage_class TEXT PRIMARY KEY CHECK (storage_class IN ('BACKUP_ARCHIVE','EXTRACTED_UNIFIED')),
  description TEXT NOT NULL,
  mutability TEXT NOT NULL
);

INSERT OR IGNORE INTO storage_classes(storage_class, description, mutability) VALUES
 ('BACKUP_ARCHIVE','Original source bytes and original file formats with immutable provenance','APPEND_ONLY'),
 ('EXTRACTED_UNIFIED','Single derived normalized actor-separated searchable representation','VERSIONED_DERIVED');

CREATE TABLE IF NOT EXISTS store_roots (
  store_id TEXT PRIMARY KEY,
  provider TEXT NOT NULL,
  folder_id TEXT,
  source_path TEXT NOT NULL,
  display_name TEXT,
  designated_role TEXT,
  trust_state TEXT NOT NULL,
  observed_size_bytes INTEGER,
  access_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  readback_ref TEXT,
  observed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS storage_objects (
  storage_object_id TEXT PRIMARY KEY,
  storage_class TEXT NOT NULL REFERENCES storage_classes(storage_class),
  store_id TEXT REFERENCES store_roots(store_id),
  provider TEXT NOT NULL,
  account_namespace TEXT,
  object_id TEXT,
  path TEXT,
  file_name TEXT,
  original_format TEXT,
  byte_size INTEGER,
  raw_sha256 TEXT,
  provider_content_hash TEXT,
  revision TEXT,
  owner_actor_id TEXT REFERENCES actors(actor_id),
  source_role TEXT,
  parent_thread_ref TEXT,
  original_timestamp TEXT,
  import_order INTEGER,
  actor_attribution_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  content_read_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  readback_ref TEXT,
  created_at TEXT NOT NULL,
  notes TEXT
);

CREATE INDEX IF NOT EXISTS ix_storage_objects_hash
  ON storage_objects(raw_sha256);
CREATE INDEX IF NOT EXISTS ix_storage_objects_provider_hash
  ON storage_objects(provider, provider_content_hash);
CREATE INDEX IF NOT EXISTS ix_storage_objects_actor
  ON storage_objects(owner_actor_id, actor_attribution_state);
CREATE INDEX IF NOT EXISTS ix_storage_objects_store
  ON storage_objects(store_id, storage_class);

CREATE TABLE IF NOT EXISTS duplicate_groups (
  duplicate_group_id TEXT PRIMARY KEY,
  identity_method TEXT NOT NULL CHECK (identity_method IN
    ('RAW_SHA256','PROVIDER_CONTENT_HASH','NOT_IDENTICAL_CONFLICT','EXTRACTED_TEXT_ONLY')),
  identity_value TEXT,
  resolution_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  normalized_payload_ref TEXT,
  created_at TEXT NOT NULL,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS duplicate_group_members (
  duplicate_group_id TEXT NOT NULL REFERENCES duplicate_groups(duplicate_group_id),
  storage_object_id TEXT NOT NULL REFERENCES storage_objects(storage_object_id),
  source_role TEXT NOT NULL,
  preserved_archive INTEGER NOT NULL DEFAULT 1 CHECK (preserved_archive=1),
  PRIMARY KEY(duplicate_group_id, storage_object_id)
);

CREATE TABLE IF NOT EXISTS actor_attribution_reviews (
  review_id TEXT PRIMARY KEY,
  source_artifact_id TEXT REFERENCES source_artifacts(artifact_id),
  conversation_id TEXT REFERENCES conversations(conversation_id),
  message_id TEXT REFERENCES raw_messages(message_id),
  actor_candidate TEXT,
  source_role TEXT,
  matching_name_signals TEXT,
  action_signals TEXT,
  relation_signals TEXT,
  parent_chain_ref TEXT,
  reviewer_or_method TEXT NOT NULL,
  attribution_state TEXT NOT NULL CHECK (attribution_state IN
    ('DIRECT','USER_ASSERTED_UNVERIFIED','INFERRED','OPEN(0)','CONFLICT','VERIFIED_BY_CROSS_SOURCE')),
  supporting_source_refs TEXT,
  reviewed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source_search_runs (
  search_run_id TEXT PRIMARY KEY,
  source_store_id TEXT REFERENCES store_roots(store_id),
  source_namespace TEXT,
  query_description TEXT NOT NULL,
  scope_root TEXT,
  started_at TEXT NOT NULL,
  completed_at TEXT,
  objects_seen INTEGER,
  content_objects_read INTEGER,
  sha256_objects_verified INTEGER,
  unreadable_objects INTEGER,
  skipped_objects INTEGER,
  state TEXT NOT NULL DEFAULT 'OPEN(0)',
  raw_result_ref TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS model_artifacts (
  model_artifact_id TEXT PRIMARY KEY,
  storage_object_id TEXT REFERENCES storage_objects(storage_object_id),
  declared_path TEXT NOT NULL,
  model_name TEXT,
  model_format TEXT,
  quantization TEXT,
  parameter_count TEXT,
  publisher TEXT,
  version TEXT,
  size_bytes INTEGER,
  sha256 TEXT,
  runtime_ref TEXT,
  api_endpoint TEXT,
  port INTEGER,
  process_id INTEGER,
  listening_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  device_readback_ref TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  notes TEXT
);

CREATE TABLE IF NOT EXISTS component_routes (
  component_route_id TEXT PRIMARY KEY,
  component_id TEXT NOT NULL REFERENCES device_component_inventory(component_id),
  target_tool_route TEXT NOT NULL,
  replacement_test_ref TEXT,
  route_state TEXT NOT NULL DEFAULT 'OPEN(0)',
  disabled_at TEXT,
  readback_ref TEXT
);
