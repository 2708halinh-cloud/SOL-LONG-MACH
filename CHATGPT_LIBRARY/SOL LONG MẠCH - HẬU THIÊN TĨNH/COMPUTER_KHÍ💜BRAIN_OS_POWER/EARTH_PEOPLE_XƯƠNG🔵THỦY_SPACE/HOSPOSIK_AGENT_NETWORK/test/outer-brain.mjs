import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createOuterBrain} from '../src/outer-brain.mjs';

const scratch=mkdtempSync(join(tmpdir(),'hosposik-outer-brain-'));
const dbPath=join(scratch,'memory.sqlite');
const watchRoot=join(scratch,'watched');
mkdirSync(watchRoot);
const db=new DatabaseSync(dbPath);
db.exec('PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;');
db.exec(
 'CREATE TABLE memory ('+
 'id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, kind TEXT NOT NULL,'+
 'text TEXT NOT NULL, meta TEXT NOT NULL, created_at TEXT NOT NULL, dedupe TEXT,'+
 'UNIQUE(agent,dedupe));'
);
const emitted=[];
const brain=createOuterBrain({
 db,
 timeZone:'Asia/Ho_Chi_Minh',
 emit:event=>emitted.push(event),
 canCompact:()=>true
});
const stop=brain.start();

try {
 const first=brain.addProfileFact({
  agent:'sol',category:'addressing',key:'pronouns',
  value:'Anh-em',source_ref:'test:user-direct:addressing',
  source_type:'user_direct',priority:100
 });
 assert.equal(first.stored,true);
 assert.equal(first.append_only,true);

 const repeated=brain.addProfileFact({
  agent:'sol',category:'addressing',key:'pronouns',
  value:'Anh-em',source_ref:'test:user-direct:addressing',
  source_type:'user_direct',priority:100
 });
 assert.equal(repeated.deduplicated,true);

 brain.addProfileFact({
  agent:'sol',category:'personal_context',key:'private-note',
  value:'private-value',source_ref:'test:user-direct:private',
  source_type:'user_direct',priority:100,sensitivity:'private'
 });
 brain.addProfileFact({
  agent:'sol',category:'active_topics',key:'archive-topic-index',
  value:{topics:[{topic:'continuity',summary:'Preserve source-linked continuity across sessions.'}]},
  source_ref:'test:archive:home-source-bundle',
  source_type:'verified_archive_derived_summary',priority:95
 });

 for (const [category,key,value] of [
  ['personality','response-style','direct_evidence_first'],
  ['language','primary-language','Vietnamese'],
  ['technical_patterns','runtime-pattern','source_readback']
 ]) {
  brain.addProfileFact({
   agent:'sol',category,key,value,
   source_ref:'test:user-direct:'+category,
   source_type:'user_direct',priority:100
  });
 }
 const workA=brain.addProfileFact({
  agent:'sol',category:'wishes',key:'work-mode',
  value:'evidence-first',source_ref:'test:archive:one',
  source_type:'verified_archive',priority:50
 });
 brain.addProfileFact({
  agent:'sol',category:'wishes',key:'work-mode',
  value:'action-first',source_ref:'test:archive:two',
  source_type:'verified_archive',priority:50
 });

 const profile=brain.getProfile('sol');
 assert.equal(profile.facts.find(f=>f.key==='private-note').redacted,true);
 assert.equal(profile.facts.find(f=>f.key==='private-note').value,null);
 assert.equal(profile.conflicts.some(c=>c.key==='work-mode'),true);
 const privateProfile=brain.getProfile('sol',{includePrivate:true});
 assert.equal(privateProfile.facts.find(f=>f.key==='private-note').value,'private-value');

 db.prepare('INSERT INTO memory(agent,kind,text,meta,created_at,dedupe) VALUES (?,?,?,?,?,?)').run(
  'sol','conversation_summary','Private conversation detail',
  JSON.stringify({sensitivity:'private',source_ref:'test:private-chat-summary'}),
  new Date().toISOString(),'private-summary-1'
 );
 db.prepare('INSERT INTO memory(agent,kind,text,meta,created_at,dedupe) VALUES (?,?,?,?,?,?)').run(
  'sol','conversation_topic','Imported source topic',
  JSON.stringify({source_ref:'test:history-import',sensitivity:'personal'}),
  new Date().toISOString(),'topic-summary-1'
 );

 const boot=brain.bootstrap({agent:'sol',session_id:'outer-brain-test-0001'});
 assert.equal(boot.status,'DEGRADED');
 assert.ok(boot.missing_required.includes('PROFILE_CONFLICTS_REQUIRE_ARBITRATION'));
 assert.equal(boot.time.time_zone,'Asia/Ho_Chi_Minh');
 assert.equal(boot.sources.account_chat_history,'NOT_EXPOSED_TO_LOCAL_SERVICE');
 assert.equal(boot.sources.cloud_archive,'NOT_CONFIGURED_BY_THIS_RUNTIME');
 assert.equal(boot.personalization.private_context_included,false);
 assert.equal(boot.location,null);
 const indexedTopic=boot.conversation_topics.find(t=>t.kind==='indexed_topic_summary');
 assert.equal(indexedTopic.text,'Preserve source-linked continuity across sessions.');
 const privateContextTopic=boot.conversation_topics.find(t=>t.kind==='private_context_summary');
 assert.equal(privateContextTopic.text,null);
 assert.equal(privateContextTopic.redacted,true);
 const sameBoot=brain.bootstrap({agent:'sol',session_id:'outer-brain-test-0001'});
 assert.equal(sameBoot.deduplicated,true);

 const resolution=brain.addProfileFact({
  agent:'sol',category:'wishes',key:'work-mode',
  value:'evidence-first-confirmed',source_ref:'test:user-resolution',
  source_type:'user_direct',priority:100,supersedes_id:workA.fact_id
 });
 assert.equal(resolution.stored,true);
 const resolvedBoot=brain.bootstrap({agent:'sol',session_id:'outer-brain-test-0003'});
 assert.equal(resolvedBoot.status,'READY');
 assert.equal(resolvedBoot.personalization.conflicts.length,0);

 const pointerOnlyBoot=brain.bootstrap({
  agent:'sol',
  session_id:'outer-brain-test-0005',
  source_retrieval:{
   status:'POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED',
   content_fetched:false,
   source_readback_verified:false,
   missing_required_receipts:['dropbox:source:required-1']
  }
 });
 assert.equal(pointerOnlyBoot.status,'DEGRADED');
 assert.ok(pointerOnlyBoot.missing_required.includes('SOURCE_CONTENT_NOT_RETRIEVED'));
 assert.equal(pointerOnlyBoot.sources.cloud_archive,
              'POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED');
 assert.equal(pointerOnlyBoot.source_retrieval.content_fetched,false);

 const indexedTopic=resolvedBoot.conversation_topics.find(t=>t.kind==='indexed_topic_summary');
 assert.ok(indexedTopic);
 assert.equal(indexedTopic.text,'Preserve source-linked continuity across sessions.');
 const privateContextTopic=resolvedBoot.conversation_topics.find(t=>t.kind==='private_context_summary');
 assert.ok(privateContextTopic);
 assert.equal(privateContextTopic.text,null);
 assert.equal(privateContextTopic.redacted,true);

 const redactedTopic=resolvedBoot.conversation_topics.find(t=>t.kind==='conversation_summary');
 assert.equal(redactedTopic.text,null);
 assert.equal(redactedTopic.redacted,true);
 const privateBoot=brain.bootstrap({
  agent:'sol',session_id:'outer-brain-test-0004',include_private:true
 });
 const visiblePrivateTopic=privateBoot.conversation_topics.find(t=>t.kind==='conversation_summary');
 assert.equal(visiblePrivateTopic.text,'Private conversation detail');
 assert.equal(visiblePrivateTopic.redacted,false);
 const visiblePrivateProfileTopic=privateBoot.conversation_topics.find(t=>t.kind==='private_context_summary');
 assert.equal(visiblePrivateProfileTopic.text,'private-value');
 assert.equal(visiblePrivateProfileTopic.redacted,false);
 const visiblePrivateProfileTopic=privateBoot.conversation_topics.find(t=>t.kind==='private_context_summary');
 assert.equal(visiblePrivateProfileTopic.text,'private-value');
 assert.equal(visiblePrivateProfileTopic.redacted,false);

 assert.throws(()=>brain.setLocation({
  agent:'sol',city:'Can Tho',country:'Vietnam',
  source_ref:'test:location:no-consent',consent:false
 }),/explicit_location_consent_required/);
 const loc=brain.setLocation({
  agent:'sol',city:'Can Tho',country:'Vietnam',
  source_ref:'test:location:consented',consent:true,ttl_minutes:60
 });
 assert.equal(loc.stored,true);
 const bootWithLocation=brain.bootstrap({
  agent:'sol',session_id:'outer-brain-test-0002',require_location:true
 });
 assert.equal(bootWithLocation.status,'READY');
 assert.equal(bootWithLocation.location.city,'Can Tho');

 assert.throws(()=>db.prepare('UPDATE profile_facts SET priority=1 WHERE id=?').run(first.fact_id),/PROFILE_FACTS_APPEND_ONLY/);
 assert.throws(()=>db.prepare('DELETE FROM profile_facts WHERE id=?').run(first.fact_id),/PROFILE_FACTS_APPEND_ONLY/);

 const watch=brain.addWatchRoot({
  path:watchRoot,source_ref:'test:watch-root',consent:true,read_mode:'metadata_only'
 });
 assert.equal(watch.stored,true);
 writeFileSync(join(watchRoot,'event.txt'),'do not read file contents');
 await new Promise(resolve=>setTimeout(resolve,500));
 assert.equal(emitted.some(e=>e.kind==='file.metadata_changed'),true);
 assert.equal(emitted[0]?.meta?.content_read,false);

 const health=brain.health();
 assert.equal(health.status,'ready');
 assert.equal(health.time_zone,'Asia/Ho_Chi_Minh');
 const maintenance=brain.maintenance('check');
 assert.equal(maintenance.status,'PASS');
 assert.equal(maintenance.source_events_deleted,0);
 assert.equal(maintenance.profile_facts_deleted,0);

 const integrity=db.prepare('PRAGMA integrity_check').get();
 assert.equal(Object.values(integrity)[0],'ok');

 console.log(JSON.stringify({
  status:'PASS',
  profile_append_only:true,
  private_context_redacted:true,
  equal_priority_conflict_detected:true,
  bootstrap_idempotent:true,
  time_zone:'Asia/Ho_Chi_Minh',
  location_consent_and_ttl:true,
  file_watcher_metadata_only:true,
  sqlite_integrity:'ok',
  account_history:'explicitly_not_claimed'
}));
} finally {
 stop();
 db.close();
 rmSync(scratch,{recursive:true,force:true});
}
