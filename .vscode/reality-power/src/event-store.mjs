import { mkdir, open, readFile } from "node:fs/promises";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { sha256, stableStringify } from "./canonical.mjs";

const ALLOWED_EVENT_TYPES = new Set([
  "WORKSPACE_ITEM_INDEXED",
  "WORKSPACE_ITEM_CHANGED",
  "WORKSPACE_ITEM_REMOVED_FROM_INDEX",
  "CONVERSATION_CAPTURED",
  "SIMULATION_RECORDED",
  "OBSERVATION_RECORDED"
]);

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export class EventStore {
  constructor({ filePath, cas, actorId = "SOL-CU-NHO" }) {
    this.filePath = path.resolve(filePath);
    this.lockPath = this.filePath + ".lock";
    this.cas = cas;
    this.actorId = actorId;
  }

  async withLock(operation) {
    await mkdir(path.dirname(this.filePath), { recursive: true });
    let handle;
    for (let attempt = 0; attempt < 50; attempt += 1) {
      try {
        handle = await open(this.lockPath, "wx", 0o600);
        break;
      } catch (error) {
        if (error.code !== "EEXIST") throw error;
        await sleep(20 + Math.min(attempt, 10) * 10);
      }
    }
    if (!handle) throw new Error("Event store lock timeout");
    try {
      return await operation();
    } finally {
      await handle.close();
      const { unlink } = await import("node:fs/promises");
      await unlink(this.lockPath).catch(() => {});
    }
  }

  async readAll({ verify = true } = {}) {
    let raw;
    try {
      raw = await readFile(this.filePath, "utf8");
    } catch (error) {
      if (error.code === "ENOENT") return [];
      throw error;
    }
    const lines = raw.split(/\r?\n/u).filter(Boolean);
    const events = lines.map((line, index) => {
      try { return JSON.parse(line); }
      catch { throw new Error("Invalid event JSON at line " + (index + 1)); }
    });
    if (!verify) return events;
    let previous = null;
    for (let index = 0; index < events.length; index += 1) {
      const event = events[index];
      const { event_hash: storedHash, ...body } = event;
      const expected = sha256(stableStringify(body));
      if (storedHash !== expected) throw new Error("Event hash mismatch at index " + index);
      if ((event.previous_event_hash ?? null) !== previous) {
        throw new Error("Event chain mismatch at index " + index);
      }
      await this.cas.get(event.payload_ref.hash);
      previous = storedHash;
    }
    return events;
  }

  async append({ type, payload, sourceRef = null, eventTime = null, providerReceipt = null, readback = null, futureScenario = false }) {
    if (!ALLOWED_EVENT_TYPES.has(type)) throw new Error("Event type is not allowed: " + type);
    const payloadBytes = Buffer.from(stableStringify(payload ?? {}), "utf8");
    const payloadRef = await this.cas.put(payloadBytes);
    return this.withLock(async () => {
      const events = await this.readAll({ verify: true });
      const previous = events.length ? events[events.length - 1].event_hash : null;
      const observedAt = new Date().toISOString();
      const effectiveEventTime = eventTime || observedAt;
      const stamp = classifyStamp({
        eventTime: effectiveEventTime,
        observedAt,
        providerReceipt,
        readback,
        futureScenario
      });
      const body = {
        schema: "SOL_EVENT_ENVELOPE/1.0",
        event_id: randomUUID(),
        event_type: type,
        actor: { kind: "AI_AGENT", id: this.actorId },
        source_ref: sourceRef,
        event_time: effectiveEventTime,
        observed_at: observedAt,
        provider_receipt: providerReceipt,
        readback,
        stamp,
        payload_ref: payloadRef,
        previous_event_hash: previous
      };
      const event = { ...body, event_hash: sha256(stableStringify(body)) };
      const handle = await open(this.filePath, "a", 0o600);
      try {
        await handle.writeFile(JSON.stringify(event) + "\n", "utf8");
        await handle.sync();
      } finally {
        await handle.close();
      }
      return event;
    });
  }

  async replay() {
    const events = await this.readAll({ verify: true });
    const state = new Map();
    for (const event of events) {
      const payload = JSON.parse((await this.cas.get(event.payload_ref.hash)).toString("utf8"));
      if (event.event_type === "WORKSPACE_ITEM_INDEXED" || event.event_type === "WORKSPACE_ITEM_CHANGED") {
        if (typeof payload.path === "string") state.set(payload.path, { ...payload, last_event_id: event.event_id, event_time: event.event_time });
      } else if (event.event_type === "WORKSPACE_ITEM_REMOVED_FROM_INDEX") {
        if (typeof payload.path === "string") state.delete(payload.path);
      }
    }
    return { event_count: events.length, indexed_items: Array.from(state.values()) };
  }
}

export function classifyStamp({ eventTime, observedAt, providerReceipt, readback, futureScenario }) {
  const eventMs = Date.parse(eventTime);
  const observedMs = Date.parse(observedAt);
  if (!Number.isFinite(eventMs) || !Number.isFinite(observedMs)) return "TIME_UNRESOLVED";
  if (eventMs > observedMs) return futureScenario ? "STAMP_BETA" : "FUTURE_UNCLASSIFIED";
  if (eventMs < observedMs) return "STAMP_OLD";
  if (providerReceipt && readback === "PASS") return "STAMP_LIVE";
  return "CURRENT_UNVERIFIED";
}
