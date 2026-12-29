PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;

CREATE TABLE IF NOT EXISTS schema_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
INSERT OR IGNORE INTO schema_meta(key,value) VALUES
 ('schema_version','1.1.0'),
 ('raw_policy','APPEND_ONLY_SOURCE_BOUND'),
 ('open_semantics','LOOP_ACTIONS_LOOP'),
 ('effective_trust_default','UNVERIFIED_PENDING_SOURCE_RECONCILIATION');

CREATE TABLE IF NOT EXISTS actors (
  actor_id TEXT PRIMARY KEY,
  entity_type TEXT NOT NULL,
  display_label TEXT NOT NULL,
  description TEXT,
  provenance_ref TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  effective_trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED_PENDING_SOURCE_RECONCILIATION',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actor_alias_candidates (
  alias_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  alias_text TEXT NOT NULL,
  platform_id TEXT,
  source_ref TEXT NOT NULL,
  confirmation_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS platforms (
  platform_id TEXT PRIMARY KEY,
  provider_name TEXT NOT NULL,
  surface_name TEXT,
  account_scope_ref TEXT,
  export_format TEXT,
  adapter_id TEXT,
  adapter_version TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED'
);

CREATE TABLE IF NOT EXISTS source_objects (
  source_id TEXT PRIMARY KEY,
  platform_id TEXT REFERENCES platforms(platform_id),
  source_actor_id TEXT REFERENCES actors(actor_id),
  source_kind TEXT NOT NULL,
  source_locator TEXT NOT NULL,
  source_object_id TEXT,
  file_name TEXT,
  mime_type TEXT,
  byte_size INTEGER,
  sha256 TEXT,
  source_modified_at TEXT,
  imported_at_utc TEXT NOT NULL,
  import_status TEXT NOT NULL DEFAULT 'DISCOVERED',
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  raw_access_state TEXT NOT NULL DEFAULT 'NOT_READ'
);

CREATE TABLE IF NOT EXISTS raw_records (
  raw_record_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES source_objects(source_id),
  record_ordinal INTEGER NOT NULL,
  raw_payload TEXT NOT NULL,
  raw_payload_sha256 TEXT NOT NULL,
  content_type TEXT NOT NULL DEFAULT 'application/json',
  created_at_utc TEXT NOT NULL,
  UNIQUE(source_id, record_ordinal)
);

CREATE TABLE IF NOT EXISTS conversations (
  conversation_id TEXT PRIMARY KEY,
  platform_id TEXT REFERENCES platforms(platform_id),
  source_id TEXT NOT NULL REFERENCES source_objects(source_id),
  platform_conversation_id TEXT,
  title_raw TEXT,
  started_at_utc TEXT,
  ended_at_utc TEXT,
  parent_conversation_id TEXT,
  thread_ref TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED'
);

CREATE TABLE IF NOT EXISTS messages (
  message_id TEXT PRIMARY KEY,
  conversation_id TEXT NOT NULL REFERENCES conversations(conversation_id),
  source_id TEXT NOT NULL REFERENCES source_objects(source_id),
  raw_record_id TEXT REFERENCES raw_records(raw_record_id),
  parent_platform_message_id TEXT,
  source_ordinal INTEGER NOT NULL,
  platform_message_id TEXT,
  speaker_raw TEXT,
  role_raw TEXT,
  actor_id TEXT REFERENCES actors(actor_id),
  timestamp_raw TEXT,
  timestamp_utc TEXT,
  content_type TEXT NOT NULL DEFAULT 'text',
  raw_text TEXT,
  normalized_text TEXT,
  raw_payload_sha256 TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  UNIQUE(source_id, conversation_id, source_ordinal)
);

CREATE TABLE IF NOT EXISTS artifacts (
  artifact_id TEXT PRIMARY KEY,
  source_id TEXT NOT NULL REFERENCES source_objects(source_id),
  artifact_name TEXT NOT NULL,
  artifact_kind TEXT NOT NULL,
  stage_label TEXT,
  byte_size INTEGER,
  sha256 TEXT,
  parent_artifact_id TEXT,
  source_actor_id TEXT REFERENCES actors(actor_id),
  owner_actor_id TEXT REFERENCES actors(actor_id),
  raw_locator TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED'
);

CREATE TABLE IF NOT EXISTS events (
  event_id TEXT PRIMARY KEY,
  event_type TEXT NOT NULL,
  event_time_raw TEXT,
  event_time_utc TEXT,
  timezone_name TEXT,
  actor_id TEXT REFERENCES actors(actor_id),
  source_id TEXT REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  artifact_id TEXT REFERENCES artifacts(artifact_id),
  parent_event_id TEXT REFERENCES events(event_id),
  event_payload_json TEXT NOT NULL,
  stamp_band TEXT,
  tense_slot INTEGER,
  phase_tag TEXT,
  action_loop_state TEXT,
  force_state TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL,
  CHECK(stamp_band IS NULL OR stamp_band IN ('STAMP_OLD','STAMP_LIVE','STAMP_BETA')),
  CHECK(tense_slot IS NULL OR tense_slot BETWEEN 1 AND 4),
  CHECK(phase_tag IS NULL OR phase_tag IN ('COMPILE-TIME','ALPHA-RUNTIME','BETA','GAMMA','DELTA','THETA')),
  CHECK(action_loop_state IN ('ACTIVE','OPEN','FALSE')),
  CHECK(force_state IN ('FORCE_ACTIVE_TRUE','OPEN','FORCE_ACTIVE_FALSE'))
);

CREATE TABLE IF NOT EXISTS memory_items (
  memory_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  origin_event_id TEXT REFERENCES events(event_id),
  source_id TEXT REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  memory_kind TEXT NOT NULL,
  memory_text TEXT NOT NULL,
  derived_text TEXT,
  transform_id TEXT,
  revision INTEGER NOT NULL DEFAULT 1,
  previous_memory_id TEXT,
  vector_ref TEXT,
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'INFERRED',
  lifecycle_state TEXT NOT NULL DEFAULT 'ACTIVE',
  CHECK(lifecycle_state IN ('ACTIVE','OPEN','FALSE'))
);

CREATE TABLE IF NOT EXISTS checkpoints (
  checkpoint_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  event_id TEXT REFERENCES events(event_id),
  state_ref TEXT NOT NULL,
  state_sha256 TEXT,
  raw_source_refs_json TEXT NOT NULL,
  receipt_ref TEXT,
  readback_ref TEXT,
  persistence_after_reentry TEXT NOT NULL DEFAULT 'UNVERIFIED',
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS action_receipts (
  receipt_id TEXT PRIMARY KEY,
  event_id TEXT REFERENCES events(event_id),
  tool_called TEXT NOT NULL,
  raw_tool_response_ref TEXT,
  artifact_id_or_hash TEXT,
  stdout_ref TEXT,
  stderr_ref TEXT,
  readback_ref TEXT,
  persisted_after_new_session TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED'
);

-- A control-loop row is a trace of one state transition, not an instruction
-- to mutate model weights or spend external tokens by itself.
CREATE TABLE IF NOT EXISTS control_loop_records (
  loop_record_id TEXT PRIMARY KEY,
  cycle_id TEXT NOT NULL,
  parent_loop_record_id TEXT REFERENCES control_loop_records(loop_record_id),
  actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  event_id TEXT REFERENCES events(event_id),
  source_id TEXT REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  stamp_band TEXT,
  tense_slot INTEGER,
  phase_tag TEXT,
  action_loop_state TEXT NOT NULL CHECK(action_loop_state IN ('ACTIVE','OPEN','FALSE')),
  force_state TEXT NOT NULL CHECK(force_state IN ('TRUE','OPEN','FALSE')),
  open_semantics TEXT,
  objective_target_json TEXT NOT NULL,
  observed_state_json TEXT NOT NULL,
  deviation_json TEXT,
  loss_token_units INTEGER NOT NULL DEFAULT 0 CHECK(loss_token_units >= 0),
  loss_response_json TEXT,
  reward_json TEXT,
  activation_json TEXT,
  optimizer_update_json TEXT,
  regularization_json TEXT,
  route_action_json TEXT,
  state_before_json TEXT NOT NULL,
  state_during_json TEXT NOT NULL,
  state_after_json TEXT NOT NULL,
  checkpoint_id TEXT REFERENCES checkpoints(checkpoint_id),
  receipt_id TEXT REFERENCES action_receipts(receipt_id),
  evidence_ref TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED_PENDING_SOURCE_RECONCILIATION',
  created_at_utc TEXT NOT NULL,
  CHECK(stamp_band IS NULL OR stamp_band IN ('STAMP_OLD','STAMP_LIVE','STAMP_BETA')),
  CHECK(tense_slot IS NULL OR tense_slot BETWEEN 1 AND 4),
  CHECK(phase_tag IS NULL OR phase_tag IN ('COMPILE-TIME','ALPHA-RUNTIME','BETA','GAMMA','DELTA','THETA')),
  CHECK((action_loop_state != 'OPEN' AND force_state != 'OPEN') OR open_semantics = 'LOOP-ACTIONS-LOOP')
);

CREATE TABLE IF NOT EXISTS behavioral_evidence (
  evidence_id TEXT PRIMARY KEY,
  subject_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  source_id TEXT NOT NULL REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  behavior_marker TEXT NOT NULL,
  observed_text_ref TEXT NOT NULL,
  correction_ref TEXT,
  user_confirmation_ref TEXT,
  recurrence_count INTEGER NOT NULL DEFAULT 1,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS coaching_relations (
  relation_id TEXT PRIMARY KEY,
  coach_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  coachee_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  source_ref TEXT NOT NULL,
  coach_role_claim TEXT NOT NULL,
  coachee_role_claim TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vector_refs (
  vector_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  memory_id TEXT REFERENCES memory_items(memory_id),
  embedding_model TEXT NOT NULL,
  embedding_revision TEXT NOT NULL,
  dimensions INTEGER NOT NULL,
  vector_uri TEXT NOT NULL,
  vector_sha256 TEXT,
  distance_metric TEXT NOT NULL DEFAULT 'cosine',
  trust_state TEXT NOT NULL DEFAULT 'INFERRED'
);

CREATE TABLE IF NOT EXISTS cache_carriers (
  cache_id TEXT PRIMARY KEY,
  cache_level TEXT NOT NULL,
  carrier_path TEXT NOT NULL,
  source_id TEXT REFERENCES source_objects(source_id),
  content_sha256 TEXT,
  cache_policy TEXT NOT NULL DEFAULT 'RELOAD_FROM_ORIGIN_IF_RAW_MISSING',
  created_at_utc TEXT NOT NULL,
  CHECK(cache_level IN ('L1','L2','L3'))
);

CREATE TABLE IF NOT EXISTS connection_routes (
  route_id TEXT PRIMARY KEY,
  device_id TEXT,
  provider TEXT,
  route_kind TEXT NOT NULL,
  endpoint_ref TEXT NOT NULL,
  priority INTEGER NOT NULL,
  health_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  last_probe_event_id TEXT REFERENCES events(event_id),
  independently_verified INTEGER NOT NULL DEFAULT 0,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS langbrand_profiles (
  langbrand_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actors(actor_id),
  profile_name TEXT NOT NULL,
  language_stack_json TEXT NOT NULL,
  lexicon_ref TEXT,
  source_id TEXT REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  revision INTEGER NOT NULL DEFAULT 1,
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED_PENDING_SOURCE_RECONCILIATION'
);

CREATE TABLE IF NOT EXISTS lexicon_terms (
  term_id TEXT PRIMARY KEY,
  exact_token TEXT NOT NULL,
  owner_actor_id TEXT REFERENCES actors(actor_id),
  source_id TEXT REFERENCES source_objects(source_id),
  raw_message_id TEXT REFERENCES messages(message_id),
  user_definition TEXT,
  usage_context TEXT,
  definition_state TEXT NOT NULL DEFAULT 'UNRESOLVED',
  normalization_target TEXT,
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED_PENDING_SOURCE_RECONCILIATION'
);

CREATE TABLE IF NOT EXISTS runtime_instances (
  runtime_instance_id TEXT PRIMARY KEY,
  actor_id TEXT REFERENCES actors(actor_id),
  platform_id TEXT REFERENCES platforms(platform_id),
  runtime_name TEXT NOT NULL,
  runtime_version TEXT,
  device_id TEXT,
  process_id TEXT,
  started_at_raw TEXT,
  started_at_utc TEXT,
  runtime_state TEXT,
  health_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
  source_id TEXT REFERENCES source_objects(source_id),
  last_readback_ref TEXT,
  trust_state TEXT NOT NULL DEFAULT 'UNVERIFIED_PENDING_SOURCE_RECONCILIATION',
  CHECK(runtime_state IS NULL OR runtime_state IN ('ACTIVE','OPEN','FALSE'))
);

-- Memory, corrections, aliases, vectors and evidence are append-only.
-- To correct a record, append a new revision/event and link it to the earlier record.
CREATE TRIGGER IF NOT EXISTS actor_alias_candidates_no_update
BEFORE UPDATE ON actor_alias_candidates BEGIN SELECT RAISE(ABORT,'alias candidates are append-only; add a new candidate'); END;
CREATE TRIGGER IF NOT EXISTS actor_alias_candidates_no_delete
BEFORE DELETE ON actor_alias_candidates BEGIN SELECT RAISE(ABORT,'alias candidates are append-only'); END;
CREATE TRIGGER IF NOT EXISTS artifacts_no_update
BEFORE UPDATE ON artifacts BEGIN SELECT RAISE(ABORT,'artifacts are append-only; add a new revision'); END;
CREATE TRIGGER IF NOT EXISTS artifacts_no_delete
BEFORE DELETE ON artifacts BEGIN SELECT RAISE(ABORT,'artifacts are append-only'); END;
CREATE TRIGGER IF NOT EXISTS memory_items_no_update
BEFORE UPDATE ON memory_items BEGIN SELECT RAISE(ABORT,'memory items are append-only; add a linked revision'); END;
CREATE TRIGGER IF NOT EXISTS memory_items_no_delete
BEFORE DELETE ON memory_items BEGIN SELECT RAISE(ABORT,'memory items are append-only'); END;
CREATE TRIGGER IF NOT EXISTS checkpoints_no_update
BEFORE UPDATE ON checkpoints BEGIN SELECT RAISE(ABORT,'checkpoints are append-only; add a new checkpoint'); END;
CREATE TRIGGER IF NOT EXISTS checkpoints_no_delete
BEFORE DELETE ON checkpoints BEGIN SELECT RAISE(ABORT,'checkpoints are append-only'); END;
CREATE TRIGGER IF NOT EXISTS behavioral_evidence_no_update
BEFORE UPDATE ON behavioral_evidence BEGIN SELECT RAISE(ABORT,'behavioral evidence is append-only'); END;
CREATE TRIGGER IF NOT EXISTS behavioral_evidence_no_delete
BEFORE DELETE ON behavioral_evidence BEGIN SELECT RAISE(ABORT,'behavioral evidence is append-only'); END;
CREATE TRIGGER IF NOT EXISTS coaching_relations_no_update
BEFORE UPDATE ON coaching_relations BEGIN SELECT RAISE(ABORT,'coaching relation claims are append-only'); END;
CREATE TRIGGER IF NOT EXISTS coaching_relations_no_delete
BEFORE DELETE ON coaching_relations BEGIN SELECT RAISE(ABORT,'coaching relation claims are append-only'); END;
CREATE TRIGGER IF NOT EXISTS langbrand_profiles_no_update
BEFORE UPDATE ON langbrand_profiles BEGIN SELECT RAISE(ABORT,'LANGBRAND profiles are append-only; add a revision'); END;
CREATE TRIGGER IF NOT EXISTS langbrand_profiles_no_delete
BEFORE DELETE ON langbrand_profiles BEGIN SELECT RAISE(ABORT,'LANGBRAND profiles are append-only'); END;
CREATE TRIGGER IF NOT EXISTS lexicon_terms_no_update
BEFORE UPDATE ON lexicon_terms BEGIN SELECT RAISE(ABORT,'lexicon terms are append-only; add a revision'); END;
CREATE TRIGGER IF NOT EXISTS lexicon_terms_no_delete
BEFORE DELETE ON lexicon_terms BEGIN SELECT RAISE(ABORT,'lexicon terms are append-only'); END;
CREATE TRIGGER IF NOT EXISTS vector_refs_no_update
BEFORE UPDATE ON vector_refs BEGIN SELECT RAISE(ABORT,'vector references are append-only; add a new vector revision'); END;
CREATE TRIGGER IF NOT EXISTS vector_refs_no_delete
BEFORE DELETE ON vector_refs BEGIN SELECT RAISE(ABORT,'vector references are append-only'); END;

CREATE INDEX IF NOT EXISTS idx_messages_conversation_ordinal ON messages(conversation_id, source_ordinal);
CREATE INDEX IF NOT EXISTS idx_messages_actor_time ON messages(actor_id, timestamp_utc);
CREATE INDEX IF NOT EXISTS idx_alias_candidates_actor ON actor_alias_candidates(actor_id, confirmation_state);
CREATE INDEX IF NOT EXISTS idx_artifacts_source_kind ON artifacts(source_id, artifact_kind);
CREATE INDEX IF NOT EXISTS idx_behavioral_subject_time ON behavioral_evidence(subject_actor_id, created_at_utc);
CREATE INDEX IF NOT EXISTS idx_lexicon_exact_token ON lexicon_terms(exact_token, owner_actor_id);
CREATE INDEX IF NOT EXISTS idx_runtime_actor_state ON runtime_instances(actor_id, health_state);
CREATE INDEX IF NOT EXISTS idx_events_actor_time ON events(actor_id, event_time_utc);
CREATE INDEX IF NOT EXISTS idx_memory_owner_created ON memory_items(owner_actor_id, created_at_utc);
CREATE INDEX IF NOT EXISTS idx_source_platform ON source_objects(platform_id);

CREATE TRIGGER IF NOT EXISTS control_loop_records_no_update
BEFORE UPDATE ON control_loop_records BEGIN SELECT RAISE(ABORT,'control loop records are append-only; add a new transition'); END;
CREATE TRIGGER IF NOT EXISTS control_loop_records_no_delete
BEFORE DELETE ON control_loop_records BEGIN SELECT RAISE(ABORT,'control loop records are append-only'); END;

CREATE INDEX IF NOT EXISTS idx_control_loop_actor_cycle ON control_loop_records(actor_id, cycle_id, created_at_utc);
CREATE INDEX IF NOT EXISTS idx_control_loop_stamp_phase ON control_loop_records(stamp_band, phase_tag, tense_slot);

CREATE TRIGGER IF NOT EXISTS raw_records_no_update
BEFORE UPDATE ON raw_records BEGIN SELECT RAISE(ABORT,'raw_records are append-only'); END;
CREATE TRIGGER IF NOT EXISTS raw_records_no_delete
BEFORE DELETE ON raw_records BEGIN SELECT RAISE(ABORT,'raw_records are append-only'); END;
CREATE TRIGGER IF NOT EXISTS messages_no_update
BEFORE UPDATE ON messages BEGIN SELECT RAISE(ABORT,'messages are append-only; append a correction event'); END;
CREATE TRIGGER IF NOT EXISTS messages_no_delete
BEFORE DELETE ON messages BEGIN SELECT RAISE(ABORT,'messages are append-only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_update
BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete
BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS receipts_no_update
BEFORE UPDATE ON action_receipts BEGIN SELECT RAISE(ABORT,'receipts are append-only'); END;
CREATE TRIGGER IF NOT EXISTS receipts_no_delete
BEFORE DELETE ON action_receipts BEGIN SELECT RAISE(ABORT,'receipts are append-only'); END;
