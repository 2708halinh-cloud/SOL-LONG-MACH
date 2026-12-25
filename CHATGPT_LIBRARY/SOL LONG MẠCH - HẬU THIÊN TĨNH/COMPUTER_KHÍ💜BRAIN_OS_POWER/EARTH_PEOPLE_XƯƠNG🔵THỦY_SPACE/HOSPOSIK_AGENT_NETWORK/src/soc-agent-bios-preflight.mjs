import {
  accessSync, constants, existsSync, lstatSync, readFileSync, statfsSync
} from 'node:fs';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const BANDS = ['delta', 'theta', 'alpha', 'beta', 'gamma'];
const TOP_KEYS = [
  'schema_version', 'agent_id', 'rhythm_profile', 'paths',
  'storage', 'limits', 'security', 'model_routing'
];
const CHILD_KEYS = {
  rhythm_profile: ['default_band', 'allowed_bands', 'heartbeat_sec'],
  paths: ['spool_dir', 'state_dir', 'wal_db_path'],
  storage: ['idempotency_key', 'min_free_mb', 'busy_timeout_ms'],
  limits: ['max_concurrency', 'max_event_storm_per_min', 'lease_ttl_sec'],
  security: ['read_only_bios', 'allow_unrestricted_shell', 'allowed_tools'],
  model_routing: ['primary', 'fallback_local', 'allow_degraded_boot']
};

function isObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}
function hasOnlyKeys(value, allowed) {
  return Object.keys(value).every(key => allowed.includes(key));
}
function expandEnv(value, env) {
  const unresolved = [];
  const expanded = value.replace(/\$\{([A-Z][A-Z0-9_]*)(?::-([^}]*))?\}/g,
    (_whole, name, fallback) => {
      const found = env[name];
      if (typeof found === 'string' && found.length) return found;
      if (fallback !== undefined) return fallback;
      unresolved.push(name);
      return '';
    });
  return {expanded, unresolved: [...new Set(unresolved)]};
}
function nearestExistingPath(candidate) {
  let current = candidate;
  while (!existsSync(current)) {
    const parent = path.dirname(current);
    if (parent === current) return null;
    current = parent;
  }
  try {
    const stat = lstatSync(current);
    if (stat.isSymbolicLink()) return null;
    return current;
  } catch {
    return null;
  }
}
function validateConfig(config) {
  const errors = [];
  const fail = (field, code) => errors.push({field, code});
  if (!isObject(config)) return [{field: '$', code: 'OBJECT_REQUIRED'}];

  if (!hasOnlyKeys(config, TOP_KEYS)) fail('$', 'ADDITIONAL_PROPERTY');
  for (const key of TOP_KEYS) if (!(key in config)) fail(key, 'REQUIRED');

  if (typeof config.schema_version !== 'string' ||
      !/^1\.[0-9]+\.[0-9]+$/.test(config.schema_version)) {
    fail('schema_version', 'PATTERN_MISMATCH');
  }
  if (typeof config.agent_id !== 'string' ||
      !/^[a-z0-9_-]{3,40}$/.test(config.agent_id)) {
    fail('agent_id', 'PATTERN_MISMATCH');
  }

  for (const section of Object.keys(CHILD_KEYS)) {
    const value = config[section];
    if (!isObject(value)) {
      fail(section, 'OBJECT_REQUIRED');
      continue;
    }
    if (!hasOnlyKeys(value, CHILD_KEYS[section])) fail(section, 'ADDITIONAL_PROPERTY');
    for (const key of CHILD_KEYS[section]) {
      if (!(key in value)) fail(section + '.' + key, 'REQUIRED');
    }
  }

  const rhythm = config.rhythm_profile;
  if (isObject(rhythm)) {
    if (!BANDS.includes(rhythm.default_band)) fail('rhythm_profile.default_band', 'ENUM_MISMATCH');
    if (!Array.isArray(rhythm.allowed_bands) || rhythm.allowed_bands.length < 1 ||
        rhythm.allowed_bands.some(x => !BANDS.includes(x)) ||
        new Set(rhythm.allowed_bands).size !== rhythm.allowed_bands.length) {
      fail('rhythm_profile.allowed_bands', 'UNIQUE_NONEMPTY_ENUM_ARRAY_REQUIRED');
    }
    if (!Array.isArray(rhythm.allowed_bands) || !rhythm.allowed_bands.includes(rhythm.default_band)) {
      fail('rhythm_profile.default_band', 'DEFAULT_NOT_IN_ALLOWED_BANDS');
    }
    if (!Number.isInteger(rhythm.heartbeat_sec) ||
        rhythm.heartbeat_sec < 1 || rhythm.heartbeat_sec > 120) {
      fail('rhythm_profile.heartbeat_sec', 'INTEGER_RANGE_1_120');
    }
  }

  const paths = config.paths;
  if (isObject(paths)) {
    for (const key of CHILD_KEYS.paths) {
      if (typeof paths[key] !== 'string' || paths[key].length < 1) {
        fail('paths.' + key, 'NONEMPTY_STRING_REQUIRED');
      }
    }
  }

  const storage = config.storage;
  if (isObject(storage)) {
    if (storage.idempotency_key !== 'event_id') fail('storage.idempotency_key', 'CONST_MISMATCH');
    if (!Number.isInteger(storage.min_free_mb) || storage.min_free_mb < 128) {
      fail('storage.min_free_mb', 'INTEGER_MIN_128');
    }
    if (!Number.isInteger(storage.busy_timeout_ms) ||
        storage.busy_timeout_ms < 500 || storage.busy_timeout_ms > 30000) {
      fail('storage.busy_timeout_ms', 'INTEGER_RANGE_500_30000');
    }
  }

  const limits = config.limits;
  if (isObject(limits)) {
    if (!Number.isInteger(limits.max_concurrency) ||
        limits.max_concurrency < 1 || limits.max_concurrency > 16) {
      fail('limits.max_concurrency', 'INTEGER_RANGE_1_16');
    }
    if (!Number.isInteger(limits.max_event_storm_per_min) ||
        limits.max_event_storm_per_min < 10 || limits.max_event_storm_per_min > 10000) {
      fail('limits.max_event_storm_per_min', 'INTEGER_RANGE_10_10000');
    }
    if (!Number.isInteger(limits.lease_ttl_sec) ||
        limits.lease_ttl_sec < 10 || limits.lease_ttl_sec > 3600) {
      fail('limits.lease_ttl_sec', 'INTEGER_RANGE_10_3600');
    }
  }

  const security = config.security;
  if (isObject(security)) {
    if (security.read_only_bios !== true) fail('security.read_only_bios', 'MUST_BE_TRUE');
    if (security.allow_unrestricted_shell !== false) {
      fail('security.allow_unrestricted_shell', 'MUST_BE_FALSE');
    }
    if (!Array.isArray(security.allowed_tools) ||
        security.allowed_tools.some(tool =>
          typeof tool !== 'string' || !/^[a-z0-9_.:-]{2,64}$/.test(tool))) {
      fail('security.allowed_tools', 'TOOL_ALLOWLIST_PATTERN_MISMATCH');
    }
  }

  const routing = config.model_routing;
  if (isObject(routing)) {
    for (const key of ['primary', 'fallback_local']) {
      if (typeof routing[key] !== 'string' || routing[key].length < 1) {
        fail('model_routing.' + key, 'NONEMPTY_STRING_REQUIRED');
      }
    }
    if (typeof routing.allow_degraded_boot !== 'boolean') {
      fail('model_routing.allow_degraded_boot', 'BOOLEAN_REQUIRED');
    }
  }
  return errors;
}

const MODULE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export function runSocAgentBiosPreflight({
  configPath = process.env.HOSPOSIK_BIOS_CONFIG ||
    path.resolve(MODULE_ROOT, 'config', 'soc-agent-bios.json'),
  rootDir = MODULE_ROOT,
  env = process.env
} = {}) {
  const errors = [];
  const warnings = [];
  let config;
  try {
    config = JSON.parse(readFileSync(configPath, 'utf8'));
  } catch (error) {
    return {
      schema: 'SOC_AGENT_BIOS_PREFLIGHT/1.0',
      status: 'BLOCKED',
      binary_result: 0,
      config_path: configPath,
      config_sha256: null,
      hard_errors: [{field: 'config', code: 'CONFIG_UNREADABLE', detail: String(error)}],
      warnings: [],
      resolved_paths: null
    };
  }

  const structural = validateConfig(config);
  if (structural.length) {
    return {
      schema: 'SOC_AGENT_BIOS_PREFLIGHT/1.0',
      status: 'BLOCKED',
      binary_result: 0,
      config_path: configPath,
      config_sha256: null,
      hard_errors: structural,
      warnings: [],
      resolved_paths: null
    };
  }

  if (config.security.read_only_bios !== true ||
      config.security.allow_unrestricted_shell !== false) {
    errors.push({field: 'security', code: 'SECURITY_HARD_LOCK'});
  }

  const resolvedPaths = {};
  const unresolvedVars = new Set();
  for (const key of CHILD_KEYS.paths) {
    const {expanded, unresolved} = expandEnv(config.paths[key], env);
    unresolved.forEach(name => unresolvedVars.add(name));
    const isAbs = path.isAbsolute(expanded);
    resolvedPaths[key] = isAbs ? path.normalize(expanded) : path.resolve(rootDir, expanded);
  }

  const hasHomeBinding = typeof env.HOME_SOURCE_DIR === 'string' &&
    env.HOME_SOURCE_DIR.trim().length > 0;
  if (!hasHomeBinding) {
    warnings.push({
      field: 'HOME_SOURCE_DIR',
      code: 'HOME_SOURCE_ROOT_UNRESOLVED',
      detail: 'The D:\\\\....\\\\HOME_SOURCE example is a locator pattern, not a resolved machine path.'
    });
  } else {
    const homePath = path.resolve(env.HOME_SOURCE_DIR);
    if (!path.isAbsolute(homePath) || !existsSync(homePath)) {
      warnings.push({field: 'HOME_SOURCE_DIR', code: 'HOME_SOURCE_PATH_NOT_READABLE'});
    } else {
      try {
        if (!lstatSync(homePath).isDirectory() || lstatSync(homePath).isSymbolicLink()) {
          warnings.push({field: 'HOME_SOURCE_DIR', code: 'HOME_SOURCE_NOT_REAL_DIRECTORY'});
        }
      } catch {
        warnings.push({field: 'HOME_SOURCE_DIR', code: 'HOME_SOURCE_PATH_NOT_READABLE'});
      }
    }
  }

  if (unresolvedVars.size) {
    warnings.push({
      field: 'paths',
      code: 'ENVIRONMENT_VARIABLES_UNRESOLVED',
      variables: [...unresolvedVars]
    });
  }

  for (const key of CHILD_KEYS.paths) {
    if (!resolvedPaths[key]) {
      warnings.push({field: 'paths.' + key, code: 'PATH_EMPTY_AFTER_EXPANSION'});
      continue;
    }
    const probe = key === 'wal_db_path' ? path.dirname(resolvedPaths[key]) : resolvedPaths[key];
    const ancestor = nearestExistingPath(probe);
    if (!ancestor) {
      warnings.push({field: 'paths.' + key, code: 'NO_EXISTING_NON_SYMLINK_ANCESTOR'});
      continue;
    }
    try {
      accessSync(ancestor, constants.R_OK | constants.W_OK);
    } catch {
      warnings.push({field: 'paths.' + key, code: 'PATH_ANCESTOR_NOT_READ_WRITE'});
    }
  }

  const diskProbe = nearestExistingPath(path.dirname(resolvedPaths.wal_db_path));
  let freeBytes = null;
  if (diskProbe) {
    try {
      const fs = statfsSync(diskProbe);
      freeBytes = Number(fs.bavail) * Number(fs.bsize);
      const required = config.storage.min_free_mb * 1024 * 1024;
      if (freeBytes < required) {
        warnings.push({
          field: 'storage.min_free_mb',
          code: 'FREE_SPACE_BELOW_MINIMUM',
          required_bytes: required,
          available_bytes: freeBytes
        });
      }
    } catch (error) {
      warnings.push({field: 'storage.min_free_mb', code: 'FREE_SPACE_PROBE_FAILED', detail: String(error)});
    }
  }

  // Hash the exact UTF-8 bytes read from the read-only BIOS file.
  const configHash = createHash('sha256').update(readFileSync(configPath)).digest('hex');
  const allowDegraded = config.model_routing.allow_degraded_boot;
  const hardFailure = errors.length > 0;
  const degraded = warnings.length > 0;
  const status = hardFailure || (degraded && !allowDegraded)
    ? 'BLOCKED'
    : degraded ? 'DEGRADED' : 'READY';

  return {
    schema: 'SOC_AGENT_BIOS_PREFLIGHT/1.0',
    status,
    binary_result: status === 'BLOCKED' ? 0 : 1,
    agent_id: config.agent_id,
    schema_version: config.schema_version,
    config_path: configPath,
    config_sha256: configHash,
    read_only_bios: true,
    rhythm_profile: config.rhythm_profile,
    resolved_paths: resolvedPaths,
    storage: config.storage,
    free_bytes: freeBytes,
    limits: config.limits,
    security: {
      read_only_bios: config.security.read_only_bios,
      allow_unrestricted_shell: config.security.allow_unrestricted_shell,
      allowed_tools: config.security.allowed_tools
    },
    model_routing: config.model_routing,
    hard_errors: errors,
    warnings,
    degraded_boot_allowed: allowDegraded
  };
}

export function isSocToolAllowed(preflight, toolName) {
  return Boolean(
    preflight &&
    ['READY', 'DEGRADED'].includes(preflight.status) &&
    Array.isArray(preflight.security?.allowed_tools) &&
    preflight.security.allowed_tools.includes(toolName)
  );
}
