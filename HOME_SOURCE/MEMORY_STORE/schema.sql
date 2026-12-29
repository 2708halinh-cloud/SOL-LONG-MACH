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

-- FTS5 is an optional migration in 002_fts5_optional.sql.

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

-- Ingestion provenance: one source may yield many messages, fragments and attachments.
CREATE TABLE IF NOT EXISTS ingestion_run (
  ingestion_run_id TEXT PRIMARY KEY,
  source_artifact_id TEXT NOT NULL REFERENCES source_artifact(source_artifact_id),
  parser_name TEXT NOT NULL,
  parser_version TEXT NOT NULL,
  started_at_utc TEXT NOT NULL,
  completed_at_utc TEXT,
  source_revision_id TEXT REFERENCES source_revision(revision_id),
  source_sha256 TEXT,
  units_discovered INTEGER,
  units_written INTEGER,
  units_open INTEGER,
  result_state TEXT NOT NULL DEFAULT 'OPEN',
  receipt_id TEXT
);

CREATE TABLE IF NOT EXISTS ingestion_unit (
  ingestion_unit_id TEXT PRIMARY KEY,
  ingestion_run_id TEXT NOT NULL REFERENCES ingestion_run(ingestion_run_id),
  source_unit_locator TEXT NOT NULL,
  native_unit_id TEXT,
  unit_kind TEXT NOT NULL,
  message_id TEXT REFERENCES message(message_id),
  attachment_id TEXT REFERENCES attachment(attachment_id),
  byte_start INTEGER,
  byte_end INTEGER,
  sequence_number INTEGER,
  parse_state TEXT NOT NULL DEFAULT 'OPEN',
  attribution_state TEXT NOT NULL DEFAULT 'OPEN',
  error_code TEXT,
  readback_ref TEXT
);

CREATE TABLE IF NOT EXISTS source_fragment (
  fragment_id TEXT PRIMARY KEY,
  source_artifact_id TEXT NOT NULL REFERENCES source_artifact(source_artifact_id),
  source_revision_id TEXT REFERENCES source_revision(revision_id),
  parent_fragment_id TEXT REFERENCES source_fragment(fragment_id),
  native_conversation_id TEXT,
  native_thread_id TEXT,
  native_message_id TEXT,
  segment_order INTEGER,
  source_byte_start INTEGER,
  source_byte_end INTEGER,
  source_locator TEXT NOT NULL,
  fragment_sha256 TEXT,
  fragment_state TEXT NOT NULL DEFAULT 'OPEN',
  attributed_actor_id TEXT REFERENCES actor(actor_id),
  attribution_state TEXT NOT NULL DEFAULT 'OPEN'
);

-- Identity attribution is a candidate graph, never an identity merge.
-- A score ranks hypotheses only; user confirmation and source readback remain separate.
CREATE TABLE IF NOT EXISTS actor_attribution_candidate (
  attribution_candidate_id TEXT PRIMARY KEY,
  ingestion_unit_id TEXT REFERENCES ingestion_unit(ingestion_unit_id),
  fragment_id TEXT REFERENCES source_fragment(fragment_id),
  message_id TEXT REFERENCES message(message_id),
  candidate_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  candidate_role TEXT,
  candidate_score REAL CHECK (candidate_score IS NULL OR
    (candidate_score >= 0.0 AND candidate_score <= 1.0)),
  method_name TEXT,
  method_version TEXT,
  evidence_count INTEGER NOT NULL DEFAULT 0,
  candidate_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (candidate_state IN
    ('PROPOSED','OPEN','ACCEPTED','REJECTED','CONFLICT')),
  accepted_by_actor_id TEXT REFERENCES actor(actor_id),
  accepted_at_utc TEXT,
  decision_receipt_id TEXT REFERENCES action_receipt(receipt_id),
  created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actor_attribution_evidence (
  attribution_evidence_id TEXT PRIMARY KEY,
  attribution_candidate_id TEXT NOT NULL REFERENCES actor_attribution_candidate(attribution_candidate_id),
  evidence_kind TEXT NOT NULL CHECK (evidence_kind IN
    ('NATIVE_AUTHOR_ROLE','NATIVE_MESSAGE_ID','DIRECT_SELF_IDENTIFICATION',
     'USER_CONFIRMED_ALIAS','PARENT_THREAD_CONTINUITY','ACTION_SEQUENCE',
     'USER_CONFIRMED_BEHAVIORAL_FEATURE','RELATIONSHIP_CONTEXT',
     'LANGUAGE_STYLE_CUE','MODEL_ROLE_SLIP','MULTI_ROLE_SIGNAL','OTHER')),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  source_message_id TEXT REFERENCES message(message_id),
  evidence_locator TEXT,
  evidence_fingerprint TEXT,
  weight REAL CHECK (weight IS NULL OR (weight >= 0.0 AND weight <= 1.0)),
  user_confirmed INTEGER NOT NULL DEFAULT 0 CHECK (user_confirmed IN (0,1)),
  independent_source INTEGER NOT NULL DEFAULT 0 CHECK (independent_source IN (0,1)),
  note_private TEXT,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE TABLE IF NOT EXISTS actor_behavior_observation (
  behavior_observation_id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  source_message_id TEXT REFERENCES message(message_id),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  feature_code TEXT NOT NULL,
  feature_version TEXT NOT NULL,
  observed_value_private TEXT,
  user_confirmed INTEGER NOT NULL DEFAULT 0 CHECK (user_confirmed IN (0,1)),
  purpose TEXT NOT NULL DEFAULT 'SOURCE_ATTRIBUTION_ONLY',
  is_authentication_factor INTEGER NOT NULL DEFAULT 0 CHECK (is_authentication_factor = 0),
  created_at_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

-- Multimodal bytes stay in their private source carrier; this table stores typed pointers.
CREATE TABLE IF NOT EXISTS message_payload (
  payload_id TEXT PRIMARY KEY,
  message_id TEXT REFERENCES message(message_id),
  source_artifact_id TEXT NOT NULL REFERENCES source_artifact(source_artifact_id),
  modality TEXT NOT NULL CHECK (modality IN
    ('TEXT','IMAGE','AUDIO','VIDEO','DOCUMENT','TOOL_RESULT','STRUCTURED_DATA','OTHER')),
  payload_locator TEXT NOT NULL,
  payload_sha256 TEXT,
  mime_type TEXT,
  byte_size INTEGER,
  parent_payload_id TEXT REFERENCES message_payload(payload_id),
  extraction_method TEXT,
  extraction_version TEXT,
  transcript_or_ocr_ref TEXT,
  vector_ref_id TEXT REFERENCES vector_index_ref(vector_ref_id),
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

-- ALPHA/BETA/GAMMA/DELTA/THETA lane names are preserved independently of their definitions.
CREATE TABLE IF NOT EXISTS processing_lane (
  lane_id TEXT PRIMARY KEY,
  lane_name TEXT NOT NULL,
  lane_role_claim TEXT,
  function_definition_ref TEXT,
  function_definition_sha256 TEXT,
  mapping_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (mapping_state IN
    ('ACTIVE','OPEN','FALSE')),
  source_actor_id TEXT REFERENCES actor(actor_id),
  created_at_utc TEXT NOT NULL,
  UNIQUE(lane_name)
);

CREATE TABLE IF NOT EXISTS pipeline_transition (
  transition_id TEXT PRIMARY KEY,
  parent_transition_id TEXT REFERENCES pipeline_transition(transition_id),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  actor_id TEXT REFERENCES actor(actor_id),
  stage_name TEXT NOT NULL,
  stage_sequence INTEGER,
  state_before TEXT,
  action_name TEXT,
  state_after TEXT NOT NULL DEFAULT 'OPEN',
  artifact_ref TEXT,
  sha256 TEXT,
  receipt_id TEXT REFERENCES action_receipt(receipt_id),
  readback_ref TEXT,
  event_time_utc TEXT NOT NULL,
  trust_state TEXT NOT NULL DEFAULT 'OPEN'
);

-- This is the measurable action loop. No row implies model-weight training or subjective pain.
CREATE TABLE IF NOT EXISTS action_cycle (
  action_cycle_id TEXT PRIMARY KEY,
  owner_actor_id TEXT NOT NULL REFERENCES actor(actor_id),
  source_message_id TEXT REFERENCES message(message_id),
  target_locator TEXT,
  state_before_ref TEXT,
  input_goal TEXT,
  assessment_json TEXT,
  plan_json TEXT,
  action_name TEXT,
  action_args_ref TEXT,
  receipt_id TEXT REFERENCES action_receipt(receipt_id),
  observed_outcome_json TEXT,
  readback_ref TEXT,
  state_after_ref TEXT,
  objective_score REAL,
  loss_token_cost INTEGER CHECK (loss_token_cost IS NULL OR loss_token_cost >= 0),
  error_penalty_token_cost INTEGER CHECK
    (error_penalty_token_cost IS NULL OR error_penalty_token_cost >= 0),
  correction_event_id TEXT REFERENCES correction_event(correction_event_id),
  policy_version TEXT,
  model_parameter_change_proof_ref TEXT,
  model_parameter_change_sha256 TEXT,
  loop_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (loop_state IN
    ('ACTIVE','OPEN','FALSE')),
  created_at_utc TEXT NOT NULL,
  completed_at_utc TEXT
);

CREATE TABLE IF NOT EXISTS memory_graph_edge (
  edge_id TEXT PRIMARY KEY,
  source_node_type TEXT NOT NULL,
  source_node_id TEXT NOT NULL,
  relation_type TEXT NOT NULL,
  target_node_type TEXT NOT NULL,
  target_node_id TEXT NOT NULL,
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  source_message_id TEXT REFERENCES message(message_id),
  weight REAL CHECK (weight IS NULL OR (weight >= 0.0 AND weight <= 1.0)),
  trust_state TEXT NOT NULL DEFAULT 'OPEN',
  created_at_utc TEXT NOT NULL
);

-- Secret payloads are NEVER stored here. Only a reference to a private vault/source carrier.
CREATE TABLE IF NOT EXISTS secret_artifact_ref (
  secret_ref_id TEXT PRIMARY KEY,
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  source_message_id TEXT REFERENCES message(message_id),
  provider_name TEXT,
  secret_kind TEXT NOT NULL,
  vault_reference TEXT,
  redacted_fingerprint_ref TEXT,
  exposure_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (exposure_state IN
    ('OPEN','PRIVATE_SOURCE_ONLY','POTENTIALLY_EXPOSED','PUBLIC_EXPOSURE_CONFIRMED','REVOKED_CONFIRMED')),
  validity_state TEXT NOT NULL DEFAULT 'NOT_TESTED' CHECK (validity_state IN
    ('NOT_TESTED','ACTIVE_CONFIRMED','EXPIRED_CONFIRMED','REVOKED_CONFIRMED','UNKNOWN')),
  validation_source_ref TEXT,
  last_checked_at_utc TEXT,
  no_secret_value_persisted INTEGER NOT NULL DEFAULT 1 CHECK (no_secret_value_persisted = 1),
  created_at_utc TEXT NOT NULL
);

-- Component inventory is metadata-only. Store exact filesystem targets in the private inventory,
-- not in the public source repository.
CREATE TABLE IF NOT EXISTS local_component_inventory (
  component_id TEXT PRIMARY KEY,
  device_id TEXT NOT NULL,
  provider_or_vendor TEXT,
  product_name TEXT NOT NULL,
  component_kind TEXT NOT NULL,
  opaque_target_ref TEXT NOT NULL,
  version_observed TEXT,
  install_state TEXT NOT NULL DEFAULT 'OPEN',
  process_state TEXT NOT NULL DEFAULT 'OPEN',
  dependency_state TEXT NOT NULL DEFAULT 'OPEN',
  route_id TEXT,
  removal_state TEXT NOT NULL DEFAULT 'NOT_AUTHORIZED_BY_READBACK',
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  observed_at_utc TEXT,
  readback_ref TEXT
);

CREATE TABLE IF NOT EXISTS tool_route_registry (
  route_id TEXT PRIMARY KEY,
  display_name TEXT NOT NULL,
  provider_namespace TEXT NOT NULL,
  capability_kind TEXT NOT NULL,
  source_locator TEXT NOT NULL,
  source_revision TEXT,
  source_sha256 TEXT,
  host_managed INTEGER NOT NULL DEFAULT 0 CHECK (host_managed IN (0,1)),
  required_carrier TEXT,
  auth_scope_ref TEXT,
  route_state TEXT NOT NULL DEFAULT 'OPEN',
  fallback_route_id TEXT REFERENCES tool_route_registry(route_id),
  last_probed_at_utc TEXT,
  last_receipt_id TEXT REFERENCES action_receipt(receipt_id),
  last_readback_ref TEXT
);

CREATE TABLE IF NOT EXISTS literal_vocabulary_claim (
  term_id TEXT PRIMARY KEY,
  literal_term TEXT NOT NULL,
  proposed_meaning TEXT,
  source_message_id TEXT REFERENCES message(message_id),
  source_artifact_id TEXT REFERENCES source_artifact(source_artifact_id),
  mapping_state TEXT NOT NULL DEFAULT 'OPEN' CHECK (mapping_state IN
    ('ACTIVE','OPEN','FALSE')),
  confirmed_by_actor_id TEXT REFERENCES actor(actor_id),
  confirmed_at_utc TEXT
);

CREATE INDEX IF NOT EXISTS idx_attribution_message
  ON actor_attribution_candidate(message_id, candidate_state);
CREATE INDEX IF NOT EXISTS idx_attribution_actor
  ON actor_attribution_candidate(candidate_actor_id, candidate_score);
CREATE INDEX IF NOT EXISTS idx_ingestion_source
  ON ingestion_run(source_artifact_id, started_at_utc);
CREATE INDEX IF NOT EXISTS idx_lane_name_state
  ON processing_lane(lane_name, mapping_state);
CREATE INDEX IF NOT EXISTS idx_secret_validity
  ON secret_artifact_ref(validity_state, exposure_state);
CREATE INDEX IF NOT EXISTS idx_component_device_state
  ON local_component_inventory(device_id, install_state, removal_state);

INSERT OR IGNORE INTO schema_meta(key,value) VALUES
  ('actor_attribution','candidate graph; scores are not proof; no identity merge by style alone'),
  ('behavioral_observation','source attribution only; never authentication or legal identity proof'),
  ('multimodal_payload','private payloads remain in source carriers; DB stores pointers and transforms'),
  ('lane_names','ALPHA,BETA,GAMMA,DELTA,THETA are separate lanes; missing function maps remain OPEN'),
  ('literal_unresolved_terms','THEATH,TRAIFAST,VISSIONS,WLL are retained verbatim until a direct definition is found'),
  ('secret_policy','secret values remain outside database, GitHub, logs and model prompts; validity NOT_TESTED until provider-native receipt'),
  ('action_loop','ACTIVE/OPEN/FALSE records observed execution; OPEN means LOOP-ACTIONS-LOOP'),
  ('model_plasticity','no parameter update is asserted without actual training receipt and independent readback');
