import test from "node:test";
import assert from "node:assert/strict";
import os from "node:os";
import path from "node:path";
import { mkdtemp, rm } from "node:fs/promises";
import { ContentAddressedStore } from "../src/content-addressed-store.mjs";
import { EventStore, classifyStamp } from "../src/event-store.mjs";
import { PowerCore } from "../src/power-core.mjs";
import { RealityGate } from "../src/reality-gate.mjs";
import { TemporalRAG } from "../src/temporal-rag.mjs";
import { WorkspaceSearch } from "../src/workspace-search.mjs";
import { sha256 } from "../src/canonical.mjs";

test("CAS deduplicates identical payloads and verifies hash on read", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "sol-cas-"));
  try {
    const cas = new ContentAddressedStore(root);
    const first = await cas.put("same");
    const second = await cas.put("same");
    assert.equal(first.hash, sha256("same"));
    assert.equal(first.created, true);
    assert.equal(second.created, false);
    assert.equal((await cas.get(first.hash)).toString("utf8"), "same");
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("event store appends chained, verifiable events and replays index projection", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "sol-events-"));
  try {
    const cas = new ContentAddressedStore(path.join(root, "cas"));
    const store = new EventStore({ filePath: path.join(root, "events.jsonl"), cas });
    await store.append({ type: "WORKSPACE_ITEM_INDEXED", payload: { path: "a.md", content_hash: sha256("a") } });
    await store.append({ type: "WORKSPACE_ITEM_CHANGED", payload: { path: "a.md", content_hash: sha256("b") } });
    const events = await store.readAll();
    assert.equal(events.length, 2);
    assert.equal(events[1].previous_event_hash, events[0].event_hash);
    const projection = await store.replay();
    assert.equal(projection.indexed_items[0].content_hash, sha256("b"));
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("time stamp classes preserve OLD, LIVE and BETA semantics", () => {
  const observedAt = "2026-12-15T10:00:00.000Z";
  assert.equal(classifyStamp({eventTime:"2026-12-14T10:00:00.000Z",observedAt,providerReceipt:"receipt",readback:"PASS"}),"STAMP_OLD");
  assert.equal(classifyStamp({eventTime:observedAt,observedAt,providerReceipt:"receipt",readback:"PASS"}),"STAMP_LIVE");
  assert.equal(classifyStamp({eventTime:"2026-12-16T10:00:00.000Z",observedAt,futureScenario:true}),"STAMP_BETA");
  assert.equal(classifyStamp({eventTime:"2026-12-16T10:00:00.000Z",observedAt,futureScenario:false}),"FUTURE_UNCLASSIFIED");
  assert.equal(classifyStamp({eventTime:observedAt,observedAt,providerReceipt:"receipt"}),"CURRENT_UNVERIFIED");
});

test("PowerCore blocks destructive operations and permits append-only actions", () => {
  const power = new PowerCore();
  assert.equal(power.authorize("search_workspace").allowed, true);
  assert.equal(power.authorize("destroy_universe").allowed, false);
  assert.equal(power.authorize("delete_all").reason, "DESTRUCTIVE_ACTIONS_DISABLED");
});

test("RealityGate refuses to decide REALITY without receipt, hash and exact readback", () => {
  const gate = new RealityGate();
  assert.equal(gate.classifyFact({ source_ref: "x" }).state, "UNVERIFIED");
  assert.equal(gate.classifyFact({
    source_ref: "file://x",
    sha256: sha256("x"),
    readback: "PASS",
    provider_receipt: "receipt-1"
  }).mapping_or_reality, "REALITY");
  assert.equal(gate.simulationPreview({ scenario: "test" }).external_effect, false);
  assert.equal(gate.verifyUnlock().unlocked, false);
});

test("TemporalRAG filters events by timestamp and marks lexical-only fallback", async () => {
  const rag = new TemporalRAG();
  await rag.index({
    id: "past",
    text: "PowerCore timeline event sourcing",
    sourceRef: "repo://a",
    contentHash: sha256("doc"),
    eventTime: "2026-01-01T00:00:00.000Z",
    observedAt: "2026-01-02T00:00:00.000Z",
    stamp: "STAMP_OLD"
  });
  const result = rag.search("PowerCore", { from: "2025-12-31T00:00:00.000Z", to: "2026-01-02T00:00:00.000Z" });
  assert.equal(result.results.length, 1);
  assert.equal(result.results[0].stamp, "STAMP_OLD");
  assert.equal(result.embedding_state, "NOT_BOUND_NO_EMBEDDINGS_CLAIMED");
});

test("workspace search marks mail and chat unbound instead of inventing connectors", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "sol-search-"));
  try {
    const search = new WorkspaceSearch({ root });
    const mail = await search.search("invoice", { scope: "mail" });
    assert.equal(mail.state, "AUTH_UNBOUND");
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
