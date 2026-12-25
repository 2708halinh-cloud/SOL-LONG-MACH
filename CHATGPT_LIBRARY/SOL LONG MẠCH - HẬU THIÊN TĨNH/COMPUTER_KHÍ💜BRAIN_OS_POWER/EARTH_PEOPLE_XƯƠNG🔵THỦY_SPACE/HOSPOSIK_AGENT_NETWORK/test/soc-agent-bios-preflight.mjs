import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync, readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {runSocAgentBiosPreflight, isSocToolAllowed} from '../src/soc-agent-bios-preflight.mjs';

const root=mkdtempSync(join(tmpdir(),'soc-bios-preflight-'));
const spool=join(root,'spool');
const state=join(root,'state');
mkdirSync(spool);
mkdirSync(state);
const configPath=join(root,'soc-agent-bios.json');
const base={
  schema_version:'1.0.0',
  agent_id:'sol-cu-nho',
  rhythm_profile:{
    default_band:'alpha',
    allowed_bands:['delta','theta','alpha','beta','gamma'],
    heartbeat_sec:30
  },
  paths:{
    spool_dir:spool,
    state_dir:state,
    wal_db_path:join(state,'memory.sqlite')
  },
  storage:{
    idempotency_key:'event_id',
    min_free_mb:128,
    busy_timeout_ms:5000
  },
  limits:{
    max_concurrency:4,
    max_event_storm_per_min:1000,
    lease_ttl_sec:120
  },
  security:{
    read_only_bios:true,
    allow_unrestricted_shell:false,
    allowed_tools:['memory.read','memory.append','session.bootstrap']
  },
  model_routing:{
    primary:'omnirouter',
    fallback_local:'ollama',
    allow_degraded_boot:true
  }
};
try {
  writeFileSync(configPath,JSON.stringify(base,null,2)+'\n');
  const before=readFileSync(configPath);
  const preflight=runSocAgentBiosPreflight({
    configPath,rootDir:root,env:{...process.env,HOME_SOURCE_DIR:root}
  });
  assert.ok(['READY','DEGRADED'].includes(preflight.status));
  assert.equal(preflight.binary_result,1);
  assert.equal(preflight.read_only_bios,true);
  assert.equal(preflight.security.allow_unrestricted_shell,false);
  assert.match(preflight.config_sha256,/^[a-f0-9]{64}$/);
  assert.equal(preflight.config_sha256,createHash('sha256').update(before).digest('hex'));
  assert.equal(isSocToolAllowed(preflight,'memory.read'),true);
  assert.equal(isSocToolAllowed(preflight,'shell.exec'),false);
  assert.deepEqual(readFileSync(configPath),before);

  const unsafe={...base,security:{...base.security,allow_unrestricted_shell:true}};
  writeFileSync(configPath,JSON.stringify(unsafe,null,2)+'\n');
  const blocked=runSocAgentBiosPreflight({configPath,rootDir:root,env:{...process.env,HOME_SOURCE_DIR:root}});
  assert.equal(blocked.status,'BLOCKED');
  assert.equal(blocked.binary_result,0);
  assert.ok(blocked.hard_errors.some(e=>e.code==='MUST_BE_FALSE'));

  writeFileSync(configPath,JSON.stringify({...base,model_routing:{...base.model_routing,allow_degraded_boot:false}},null,2)+'\n');
  const noHomeBinding=runSocAgentBiosPreflight({
    configPath,rootDir:root,env:{...process.env,HOME_SOURCE_DIR:undefined}
  });
  assert.equal(noHomeBinding.status,'BLOCKED');
  assert.ok(noHomeBinding.warnings.some(w=>w.code==='HOME_SOURCE_ROOT_UNRESOLVED'));

  console.log(JSON.stringify({
    status:'PASS',
    valid_config:'READY_OR_ALLOWED_DEGRADED',
    unsafe_shell:'BLOCKED',
    degraded_without_home_source:'BLOCKED_WHEN_NOT_ALLOWED',
    exact_config_sha256:true,
    bios_config_unchanged:true,
    tool_allowlist_enforced_by_preflight:true
  }));
} finally {
  rmSync(root,{recursive:true,force:true});
}
