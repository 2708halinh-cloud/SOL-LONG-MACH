import {createHash, randomUUID} from 'node:crypto';
import {
  existsSync, lstatSync, readdirSync, watch as fsWatch
} from 'node:fs';
import {extname, isAbsolute, join, relative, resolve} from 'node:path';

const CATEGORIES = new Set([
  'addressing', 'personality', 'wishes', 'personal_context',
  'language', 'technical_patterns', 'active_topics'
]);
const SECRET_SEGMENT = /(^|[\\/])(?:\.env(?:\..*)?|\.ssh|\.gnupg|cookies?|credentials?|secrets?|private.?keys?)([\\/]|$)/i;
const IGNORED_DIRS = new Set([
  '.git', 'node_modules', '.venv', 'venv', '__pycache__',
  'System Volume Information', '$RECYCLE.BIN'
]);
const MAX_WATCH_DIRS = 256;
const MAX_WATCH_DEPTH = 8;
const MAX_PROFILE_VALUE_BYTES = 8192;

function sha256(value) {
  return createHash('sha256').update(String(value), 'utf8').digest('hex');
}
function isoNow() { return new Date().toISOString(); }
function parseJson(value, fallback = {}) {
  try { return JSON.parse(value); } catch { return fallback; }
}
function validAgent(value) {
  return typeof value === 'string' && /^[a-z][a-z0-9_-]{1,62}$/.test(value);
}
function formatTime(timeZone) {
  const now = new Date();
  let local;
  try {
    local = new Intl.DateTimeFormat('vi-VN', {
      timeZone, dateStyle: 'full', timeStyle: 'long'
    }).format(now);
  } catch {
    local = now.toISOString();
  }
  return {utc: now.toISOString(), time_zone: timeZone, local};
}
function safeFileExtension(name) {
  const ext = extname(name || '').toLowerCase();
  return /^[.][a-z0-9]{1,10}$/.test(ext) ? ext : '';
}

export function createOuterBrain({
  db,
  timeZone = process.env.HOSPOSIK_TIME_ZONE || 'Asia/Ho_Chi_Minh',
  emit = () => {},
  touch = () => {},
  checkpoint = () => {},
  assertWriterLease = () => {},
  canCompact = () => true
}) {
  if (!db) throw new TypeError('DatabaseSync instance is required');

  db.exec([
    'CREATE TABLE IF NOT EXISTS profile_facts (',
    ' id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, category TEXT NOT NULL,',
    ' fact_key TEXT NOT NULL, value_json TEXT NOT NULL, source_ref TEXT NOT NULL,',
    ' source_type TEXT NOT NULL, priority INTEGER NOT NULL CHECK(priority BETWEEN 0 AND 100),',
    ' sensitivity TEXT NOT NULL, permission_scope TEXT NOT NULL, verified_at TEXT,',
    ' created_at TEXT NOT NULL, supersedes_id INTEGER, dedupe_hash TEXT NOT NULL UNIQUE',
    ');',
    'CREATE INDEX IF NOT EXISTS idx_profile_facts_lookup ON profile_facts(agent,category,fact_key,priority,id);',
    'CREATE TABLE IF NOT EXISTS location_context (',
    ' id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, city TEXT, region TEXT, country TEXT,',
    ' source_ref TEXT NOT NULL, consent_scope TEXT NOT NULL, created_at TEXT NOT NULL,',
    ' expires_at TEXT NOT NULL, dedupe_hash TEXT NOT NULL UNIQUE',
    ');',
    'CREATE TABLE IF NOT EXISTS session_bootstraps (',
    ' session_id TEXT PRIMARY KEY, agent TEXT NOT NULL, status TEXT NOT NULL,',
    ' created_at TEXT NOT NULL, snapshot_json TEXT NOT NULL',
    ');',
    'CREATE TABLE IF NOT EXISTS watch_roots (',
    ' id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT NOT NULL UNIQUE, source_ref TEXT NOT NULL,',
    ' enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL',
    ');',
    'CREATE TABLE IF NOT EXISTS maintenance_runs (',
    ' id INTEGER PRIMARY KEY AUTOINCREMENT, mode TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL',
    ');',
    'CREATE TRIGGER IF NOT EXISTS memory_no_update BEFORE UPDATE ON memory',
    " BEGIN SELECT RAISE(ABORT, 'MEMORY_APPEND_ONLY'); END;",
    'CREATE TRIGGER IF NOT EXISTS memory_no_delete BEFORE DELETE ON memory',
    " BEGIN SELECT RAISE(ABORT, 'MEMORY_APPEND_ONLY'); END;",
    'CREATE TRIGGER IF NOT EXISTS profile_facts_no_update BEFORE UPDATE ON profile_facts',
    " BEGIN SELECT RAISE(ABORT, 'PROFILE_FACTS_APPEND_ONLY'); END;",
    'CREATE TRIGGER IF NOT EXISTS profile_facts_no_delete BEFORE DELETE ON profile_facts',
    " BEGIN SELECT RAISE(ABORT, 'PROFILE_FACTS_APPEND_ONLY'); END;",
    'CREATE TRIGGER IF NOT EXISTS location_context_no_update BEFORE UPDATE ON location_context',
    " BEGIN SELECT RAISE(ABORT, 'LOCATION_CONTEXT_APPEND_ONLY'); END;",
    'CREATE TRIGGER IF NOT EXISTS location_context_no_delete BEFORE DELETE ON location_context',
    " BEGIN SELECT RAISE(ABORT, 'LOCATION_CONTEXT_APPEND_ONLY'); END;"
  ].join('\n'));

  const insertFact = db.prepare(
    'INSERT OR IGNORE INTO profile_facts ' +
    '(agent,category,fact_key,value_json,source_ref,source_type,priority,sensitivity,permission_scope,verified_at,created_at,supersedes_id,dedupe_hash) ' +
    'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)'
  );
  const factsForAgent = db.prepare('SELECT * FROM profile_facts WHERE agent=? ORDER BY priority DESC,id DESC');
  const factById = db.prepare('SELECT * FROM profile_facts WHERE id=?');
  const insertLocation = db.prepare(
    'INSERT OR IGNORE INTO location_context ' +
    '(agent,city,region,country,source_ref,consent_scope,created_at,expires_at,dedupe_hash) VALUES (?,?,?,?,?,?,?,?,?)'
  );
  const latestLocation = db.prepare(
    'SELECT * FROM location_context WHERE agent=? AND expires_at>? ORDER BY id DESC LIMIT 1'
  );
  const insertWatchRoot = db.prepare(
    'INSERT OR IGNORE INTO watch_roots(path,source_ref,enabled,created_at) VALUES (?,?,1,?)'
  );
  const listWatchRootsStmt = db.prepare('SELECT * FROM watch_roots WHERE enabled=1 ORDER BY id');
  const topicEvents = db.prepare(
    "SELECT * FROM memory WHERE agent=? AND kind IN ('conversation_topic','conversation_summary','source_index_registered','history_import_summary') ORDER BY id DESC LIMIT 30"
  );
  const saveSession = db.prepare(
    'INSERT OR IGNORE INTO session_bootstraps(session_id,agent,status,created_at,snapshot_json) VALUES (?,?,?,?,?)'
  );
  const getSession = db.prepare('SELECT * FROM session_bootstraps WHERE session_id=?');
  const saveMaintenance = db.prepare(
    'INSERT INTO maintenance_runs(mode,result_json,created_at) VALUES (?,?,?)'
  );

  const activeWatchers = new Map();
  const watcherErrors = [];
  let runtimeMode = 'ACTIVE';
  let lastActivityAt = Date.now();
  let lastMaintenanceAt = 0;
  let maintenanceTimer = null;
  let stopping = false;

  function touchLocal() {
    lastActivityAt = Date.now();
    runtimeMode = 'ACTIVE';
    touch();
  }

  function addProfileFact(value) {
    touchLocal();
    const agent = value.agent || 'sol';
    if (!validAgent(agent)) throw new Error('invalid_agent');
    if (!CATEGORIES.has(value.category)) throw new Error('invalid_profile_category');
    if (typeof value.key !== 'string' || !/^[a-zA-Z0-9_.-]{1,80}$/.test(value.key)) {
      throw new Error('invalid_profile_key');
    }
    if (value.value === undefined) throw new Error('profile_value_required');
    const valueJson = JSON.stringify(value.value);
    if (Buffer.byteLength(valueJson, 'utf8') > MAX_PROFILE_VALUE_BYTES) {
      throw new Error('profile_value_too_large');
    }
    if (typeof value.source_ref !== 'string' || !value.source_ref.trim()) {
      throw new Error('source_ref_required');
    }
    const priority = Number.isInteger(value.priority) ? value.priority : 50;
    if (priority < 0 || priority > 100) throw new Error('invalid_priority');
    const sensitivity = value.sensitivity ||
      (value.category === 'personal_context' ? 'private' : 'personal');
    const permissionScope = value.permission_scope || 'context_read';
    const createdAt = isoNow();
    const sourceType = value.source_type || 'user_direct_or_verified_archive';
    const supersedesId = value.supersedes_id ?? null;
    if (supersedesId !== null) {
      const old = factById.get(supersedesId);
      if (!old || old.agent !== agent || old.category !== value.category || old.fact_key !== value.key) {
        throw new Error('supersedes_target_mismatch');
      }
    }
    const dedupeHash = sha256([
      agent, value.category, value.key, valueJson, value.source_ref,
      sourceType, priority, sensitivity, permissionScope, supersedesId
    ].join('\u001f'));
    assertWriterLease();
    const result = insertFact.run(
      agent, value.category, value.key, valueJson, value.source_ref,
      sourceType, priority, sensitivity, permissionScope,
      value.verified_at || null, createdAt, supersedesId, dedupeHash
    );
    if (result.changes) checkpoint();
    return {
      stored: result.changes === 1,
      deduplicated: result.changes === 0,
      fact_id: result.changes ? Number(result.lastInsertRowid) : null,
      category: value.category,
      key: value.key,
      append_only: true
    };
  }

  function getProfile(agent = 'sol', {includePrivate = false} = {}) {
    if (!validAgent(agent)) throw new Error('invalid_agent');
    const rows = factsForAgent.all(agent);
    const superseded = new Set(rows.map(row => row.supersedes_id).filter(Boolean));
    const groups = new Map();
    for (const row of rows) {
      if (superseded.has(row.id)) continue;
      const groupKey = row.category + '\u001f' + row.fact_key;
      if (!groups.has(groupKey)) groups.set(groupKey, []);
      groups.get(groupKey).push(row);
    }
    const facts = [];
    const conflicts = [];
    for (const candidates of groups.values()) {
      const maxPriority = Math.max(...candidates.map(row => row.priority));
      const top = candidates.filter(row => row.priority === maxPriority);
      const distinct = new Set(top.map(row => row.value_json));
      if (distinct.size > 1) {
        conflicts.push({
          category: top[0].category,
          key: top[0].fact_key,
          fact_ids: top.map(row => row.id),
          reason: 'EQUAL_PRIORITY_CONFLICT_REQUIRES_EXPLICIT_SUPERSESSION'
        });
        continue;
      }
      const row = top[0];
      const privateFact = row.sensitivity === 'private' || row.category === 'personal_context';
      facts.push({
        category: row.category,
        key: row.fact_key,
        value: privateFact && !includePrivate ? null : parseJson(row.value_json, row.value_json),
        redacted: privateFact && !includePrivate,
        source_ref: row.source_ref,
        source_type: row.source_type,
        priority: row.priority,
        sensitivity: row.sensitivity,
        permission_scope: row.permission_scope,
        verified_at: row.verified_at,
        fact_id: row.id
      });
    }
    facts.sort((a, b) => a.category.localeCompare(b.category) || a.key.localeCompare(b.key));
    return {
      agent, facts, conflicts,
      categories_available: [...new Set(facts.map(f => f.category))],
      private_context_present: rows.some(r => r.category === 'personal_context'),
      private_context_included: includePrivate,
      source_count: new Set(rows.map(r => r.source_ref)).size
    };
  }

  function setLocation(value) {
    touchLocal();
    const agent = value.agent || 'sol';
    if (!validAgent(agent)) throw new Error('invalid_agent');
    if (value.consent !== true) throw new Error('explicit_location_consent_required');
    if (typeof value.source_ref !== 'string' || !value.source_ref.trim()) {
      throw new Error('location_source_ref_required');
    }
    const city = typeof value.city === 'string' ? value.city.trim().slice(0, 100) : null;
    const region = typeof value.region === 'string' ? value.region.trim().slice(0, 100) : null;
    const country = typeof value.country === 'string' ? value.country.trim().slice(0, 100) : null;
    if (!city && !region && !country) throw new Error('coarse_location_required');
    const createdAt = isoNow();
    const ttlMinutes = Math.min(1440, Math.max(5, Number(value.ttl_minutes) || 60));
    const expiresAt = new Date(Date.now() + ttlMinutes * 60_000).toISOString();
    const consentScope = 'CITY_REGION_COUNTRY_ONLY';
    const dedupeHash = sha256([agent,city,region,country,value.source_ref,expiresAt].join('\u001f'));
    assertWriterLease();
    const result = insertLocation.run(
      agent, city, region, country, value.source_ref, consentScope,
      createdAt, expiresAt, dedupeHash
    );
    if (result.changes) checkpoint();
    return {
      stored: result.changes === 1,
      deduplicated: result.changes === 0,
      precision: 'CITY_REGION_COUNTRY',
      expires_at: expiresAt
    };
  }

  function getLocation(agent) {
    const row = latestLocation.get(agent, isoNow());
    if (!row) return null;
    return {
      city: row.city, region: row.region, country: row.country,
      precision: 'CITY_REGION_COUNTRY',
      source_ref: row.source_ref, observed_at: row.created_at, expires_at: row.expires_at
    };
  }

  function addWatchRoot(value) {
    touchLocal();
    if (value.consent !== true) throw new Error('explicit_watch_consent_required');
    if (value.read_mode !== 'metadata_only') throw new Error('metadata_only_required');
    if (typeof value.source_ref !== 'string' || !value.source_ref.trim()) {
      throw new Error('watch_source_ref_required');
    }
    if (typeof value.path !== 'string' || !isAbsolute(value.path)) {
      throw new Error('absolute_watch_path_required');
    }
    const path = resolve(value.path);
    if (SECRET_SEGMENT.test(path)) throw new Error('sensitive_path_blocked');
    const rootStat = lstatSync(path);
    if (!rootStat.isDirectory() || rootStat.isSymbolicLink()) {
      throw new Error('watch_root_must_be_real_directory');
    }
    assertWriterLease();
    const result = insertWatchRoot.run(path, value.source_ref, isoNow());
    if (result.changes) {
      checkpoint();
      attachRoot({id: Number(result.lastInsertRowid), path});
    }
    return {
      stored: result.changes === 1,
      path_ref: sha256(path).slice(0, 16),
      read_mode: 'metadata_only'
    };
  }

  function listWatchRoots() {
    return listWatchRootsStmt.all().map(row => ({
      id: row.id,
      path_ref: sha256(row.path).slice(0, 16),
      source_ref: row.source_ref,
      enabled: Boolean(row.enabled),
      read_mode: 'metadata_only'
    }));
  }

  function recordFileEvent(rootId, rootPath, dirPath, eventType, filename) {
    if (!filename) return;
    touchLocal();
    const name = String(filename);
    if (!name || name.startsWith('.') || SECRET_SEGMENT.test(name) || IGNORED_DIRS.has(name)) return;
    const fullPath = resolve(dirPath, name);
    const rel = relative(rootPath, fullPath);
    if (!rel || rel.startsWith('..') || isAbsolute(rel)) return;
    let fileStat = null;
    try {
      const s = lstatSync(fullPath);
      if (s.isSymbolicLink() || s.isDirectory()) return;
      fileStat = {size: s.size, mtime_ms: Math.trunc(s.mtimeMs)};
    } catch {}
    const meta = {
      root_id: rootId,
      relative_path_sha256: sha256(rel),
      extension: safeFileExtension(name),
      event_type: String(eventType),
      file_exists: Boolean(fileStat),
      size_bytes: fileStat?.size ?? null,
      mtime_ms: fileStat?.mtime_ms ?? null,
      content_read: false
    };
    const eventId = sha256(JSON.stringify(meta)).slice(0, 96);
    const createdAt = isoNow();
    emit({
      event_id: eventId,
      agent: 'sol',
      kind: 'file.metadata_changed',
      text: 'Filesystem metadata changed',
      meta,
      created_at: createdAt
    });
  }

  function walkDirectories(rootPath) {
    const result = [];
    const queue = [{path: rootPath, depth: 0}];
    while (queue.length && result.length < MAX_WATCH_DIRS) {
      const item = queue.shift();
      result.push(item.path);
      if (item.depth >= MAX_WATCH_DEPTH) continue;
      let entries = [];
      try { entries = readdirSync(item.path, {withFileTypes: true}); } catch { continue; }
      for (const entry of entries) {
        if (!entry.isDirectory() || entry.isSymbolicLink() ||
            IGNORED_DIRS.has(entry.name) || entry.name.startsWith('.')) continue;
        const next = join(item.path, entry.name);
        if (SECRET_SEGMENT.test(next)) continue;
        queue.push({path: next, depth: item.depth + 1});
        if (result.length + queue.length >= MAX_WATCH_DIRS) break;
      }
    }
    return result;
  }

  function attachRoot(record) {
    if (activeWatchers.has(record.id)) return;
    try {
      const rootPath = resolve(record.path);
      if (!existsSync(rootPath) || !lstatSync(rootPath).isDirectory()) {
        watcherErrors.push({root_id: record.id, error: 'ROOT_MISSING_OR_NOT_DIRECTORY'});
        return;
      }
      const dirs = walkDirectories(rootPath);
      const watchers = [];
      for (const dir of dirs) {
        try {
          const watcher = fsWatch(dir, {persistent: false}, (eventType, filename) => {
            try { recordFileEvent(record.id, rootPath, dir, eventType, filename); }
            catch (error) {
              watcherErrors.push({root_id: record.id, error: String(error).slice(0, 300)});
            }
          });
          watcher.on('error', error => watcherErrors.push({
            root_id: record.id, error: String(error).slice(0, 300)
          }));
          watchers.push(watcher);
        } catch (error) {
          watcherErrors.push({root_id: record.id, error: String(error).slice(0, 300)});
        }
      }
      activeWatchers.set(record.id, watchers);
    } catch (error) {
      watcherErrors.push({root_id: record.id, error: String(error).slice(0, 300)});
    }
  }

  function startWatchers() {
    for (const row of listWatchRootsStmt.all()) attachRoot({id: row.id, path: row.path});
  }

  function idleMilliseconds() {
    return Math.max(0, Date.now() - lastActivityAt);
  }

  function maintenance(mode = 'check', observedIdleMs = null) {
    if (!['check', 'compact'].includes(mode)) throw new Error('invalid_maintenance_mode');
    const idleForMs = Number.isFinite(observedIdleMs)
      ? Math.max(0, observedIdleMs)
      : idleMilliseconds();
    if (mode === 'compact' && (!canCompact() || idleForMs < 300_000)) {
      return {
        status: 'SKIPPED',
        reason: 'COMPACTION_REQUIRES_IDLE_RUNTIME_AND_NO_ACTIVE_STREAMS',
        idle_ms: idleForMs,
        mode
      };
    }
    assertWriterLease();
    touchLocal();
    const integrity = db.prepare('PRAGMA integrity_check').all();
    const integrityOk = integrity.length === 1 && Object.values(integrity[0])[0] === 'ok';
    const before = db.prepare('PRAGMA page_count').get();
    const beforePages = Number(Object.values(before || {})[0] || 0);
    db.exec('PRAGMA optimize;');
    let vacuumed = false;
    if (mode === 'compact' && integrityOk) {
      db.exec('PRAGMA wal_checkpoint(TRUNCATE); VACUUM;');
      vacuumed = true;
    } else {
      db.exec('PRAGMA wal_checkpoint(PASSIVE);');
    }
    const after = db.prepare('PRAGMA page_count').get();
    const result = {
      status: integrityOk ? 'PASS' : 'FAIL',
      mode,
      integrity_check: integrity.map(row => Object.values(row)[0]),
      page_count_before: beforePages,
      page_count_after: Number(Object.values(after || {})[0] || 0),
      vacuumed,
      source_events_deleted: 0,
      profile_facts_deleted: 0,
      wal_mode: 'WAL',
      synchronous: 'FULL',
      checked_at: isoNow()
    };
    assertWriterLease();
    saveMaintenance.run(mode, JSON.stringify(result), isoNow());
    lastMaintenanceAt = Date.now();
    checkpoint();
    return result;
  }

  function bootstrap(value = {}) {
    touchLocal();
    const agent = value.agent || 'sol';
    if (!validAgent(agent)) throw new Error('invalid_agent');
    const sessionId = value.session_id || randomUUID();
    if (typeof sessionId !== 'string' || sessionId.length < 8 || sessionId.length > 128) {
      throw new Error('invalid_session_id');
    }
    const existing = getSession.get(sessionId);
    if (existing) return {...parseJson(existing.snapshot_json), deduplicated: true};

    const profile = getProfile(agent, {includePrivate: value.include_private === true});
    const topics = topicEvents.all(agent).map(row => {
      const envelope = parseJson(row.meta);
      const meta = envelope.meta && typeof envelope.meta === 'object' ? envelope.meta : envelope;
      const privateEvent = meta.sensitivity === 'private' || meta.category === 'personal_context';
      const redact = privateEvent && value.include_private !== true;
      return {
        event_id: envelope.event_id || row.id,
        kind: envelope.kind || row.kind,
        text: redact ? null : (envelope.text || row.text),
        meta: redact
          ? {sensitivity:'private',redacted:true,source_ref:meta.source_ref || null}
          : meta,
        redacted: redact,
        occurred_at: envelope.created_at || row.created_at
      };
    });
    const profileTopics = profile.facts.flatMap(fact => {
      if (fact.category === 'active_topics') {
        const indexed = Array.isArray(fact.value?.topics) ? fact.value.topics : [];
        return indexed.filter(topic => topic && typeof topic.summary === 'string').map((topic, index) => ({
          event_id: 'profile_fact:' + fact.fact_id + ':topic:' + index,
          kind: 'indexed_topic_summary',
          text: fact.redacted ? null : topic.summary,
          meta: fact.redacted
            ? {sensitivity:'private',redacted:true,source_ref:fact.source_ref}
            : {topic:topic.topic || 'unclassified',source_refs:String(fact.source_ref || '').split(';').filter(Boolean),
               source_type:fact.source_type,derived_summary:true},
          redacted: Boolean(fact.redacted),
          occurred_at: fact.verified_at || null
        }));
      }
      if (fact.category === 'personal_context') {
        const privateValue = fact.value;
        const privateText = typeof privateValue === 'string'
          ? privateValue
          : (privateValue && typeof privateValue.summary === 'string' ? privateValue.summary : null);
        return [{
          event_id: 'profile_fact:' + fact.fact_id + ':private_context',
          kind: 'private_context_summary',
          text: fact.redacted ? null : privateText,
          meta: fact.redacted
            ? {sensitivity:'private',redacted:true,source_ref:fact.source_ref}
            : {sensitivity:'private',source_refs:String(fact.source_ref || '').split(';').filter(Boolean),
               access_rule:'ON_DEMAND_ONLY',source_type:fact.source_type},
          redacted: Boolean(fact.redacted),
          occurred_at: fact.verified_at || null
        }];
      }
      return [];
    });
    const conversationTopics = [...topics, ...profileTopics];
    const hasTopicSummaries = topics.length > 0 ||
      profileTopics.some(topic => topic.kind === 'indexed_topic_summary');
    const location = getLocation(agent);
    const factsAvailable = profile.facts.length > 0;
    const requestedLocation = value.require_location === true;
    const sourceRetrieval = value.source_retrieval || null;
    const sourceStatus = {
      personalization: factsAvailable ? 'AVAILABLE' : 'NOT_SEEDED',
      local_conversation_summaries: hasTopicSummaries
        ? (topics.length ? 'AVAILABLE' : 'AVAILABLE_DERIVED_INDEX') : 'NOT_IMPORTED',
      account_chat_history: 'NOT_EXPOSED_TO_LOCAL_SERVICE',
      cloud_archive: sourceRetrieval?.status || 'NOT_CONFIGURED_BY_THIS_RUNTIME',
      local_watchers: activeWatchers.size ? 'ACTIVE' : 'NO_ROOTS_CONFIGURED',
      time: 'AVAILABLE',
      location: location ? 'AVAILABLE' : 'NO_AUTHORIZED_FRESH_LOCATION'
    };
    const missingRequired = [];
    const requiredProfileCategories = ['addressing', 'personality', 'wishes', 'language', 'technical_patterns'];
    const missingProfileCategories = requiredProfileCategories.filter(
      category => !profile.categories_available.includes(category)
    );
    if (!factsAvailable) missingRequired.push('PERSONALIZATION_NOT_SEEDED');
    if (missingProfileCategories.length) missingRequired.push('PERSONALIZATION_CATEGORIES_MISSING');
    if (!hasTopicSummaries) missingRequired.push('CONVERSATION_HISTORY_NOT_IMPORTED');
    if (sourceRetrieval && sourceRetrieval.status !== 'VERIFIED') {
      missingRequired.push('SOURCE_CONTENT_NOT_RETRIEVED');
    }
    if (profile.conflicts.length) missingRequired.push('PROFILE_CONFLICTS_REQUIRE_ARBITRATION');
    if (requestedLocation && !location) missingRequired.push('LOCATION_REQUIRED_BUT_UNAVAILABLE');
    const degraded = missingRequired.length > 0;
    const snapshot = {
      schema: 'HOSPOSIK_OUTER_BRAIN_BOOTSTRAP/1.0',
      session_id: sessionId,
      agent,
      status: degraded ? 'DEGRADED' : 'READY',
      degraded,
      missing_required: missingRequired,
      missing_profile_categories: missingProfileCategories,
      generated_at: isoNow(),
      time: formatTime(timeZone),
      location,
      personalization: profile,
      conversation_topics: conversationTopics,
      personalization_sources: value.personalization_sources || [],
      source_retrieval: sourceRetrieval,
      sources: sourceStatus,
      runtime: {
        mode: runtimeMode,
        idle_seconds: Math.floor((Date.now() - lastActivityAt) / 1000),
        event_bus: 'HOSPOSIK_SQLITE_WAL_SSE',
        persistent_storage: 'SQLITE_WAL_FULL',
        file_watcher: 'METADATA_ONLY',
        raw_history_preserved: true
      },
      guardrails: {
        source_provenance_required: true,
        explicit_supersession_required_for_profile_conflicts: true,
        private_context_redacted_by_default: !value.include_private,
        precise_location_not_stored: true,
        local_account_history_api_assumed: false,
        no_fabricated_source_data: true
      },
      deduplicated: false
    };
    assertWriterLease();
    saveSession.run(sessionId, agent, snapshot.status, snapshot.generated_at, JSON.stringify(snapshot));
    return snapshot;
  }

  function health() {
    return {
      service: 'HOSPOSIK_OUTER_BRAIN',
      status: 'ready',
      runtime_mode: runtimeMode,
      profile_facts: Number(db.prepare('SELECT COUNT(*) AS n FROM profile_facts').get().n),
      watch_roots_active: activeWatchers.size,
      watcher_errors: watcherErrors.slice(-10),
      time_zone: timeZone,
      local_history_api: false,
      last_maintenance_at: lastMaintenanceAt ? new Date(lastMaintenanceAt).toISOString() : null
    };
  }

  function start() {
    startWatchers();
    maintenanceTimer = setInterval(() => {
      if (stopping) return;
      const idleMs = Date.now() - lastActivityAt;
      runtimeMode = idleMs >= 120_000 ? 'IDLE_STANDBY' : 'ACTIVE';
      if (idleMs >= 600_000 && Date.now() - lastMaintenanceAt >= 3_600_000) {
        try { maintenance('compact'); }
        catch (error) {
          watcherErrors.push({root_id: null, error: 'MAINTENANCE:' + String(error).slice(0, 300)});
        }
      }
    }, 60_000);
    maintenanceTimer.unref?.();
    return () => {
      stopping = true;
      if (maintenanceTimer) clearInterval(maintenanceTimer);
      for (const watchers of activeWatchers.values()) {
        for (const watcher of watchers) {
          try { watcher.close(); } catch {}
        }
      }
      activeWatchers.clear();
    };
  }

  return {
    addProfileFact, getProfile, setLocation, addWatchRoot, listWatchRoots,
    bootstrap, maintenance, health, start, touch: touchLocal, idleMilliseconds
  };
}
