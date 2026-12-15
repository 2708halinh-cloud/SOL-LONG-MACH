import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { readFile } from "node:fs/promises";
import { ContentAddressedStore } from "./content-addressed-store.mjs";
import { EventStore } from "./event-store.mjs";
import { PowerCore } from "./power-core.mjs";
import { RealityGate } from "./reality-gate.mjs";
import { TemporalRAG } from "./temporal-rag.mjs";
import { WorkspaceSearch } from "./workspace-search.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const appRoot = path.resolve(here, "..");
const dataRoot = path.join(appRoot, "data");
const config = JSON.parse(await readFile(path.join(appRoot, "agent.config.json"), "utf8"));
const cas = new ContentAddressedStore(path.join(dataRoot, "cas"));
const events = new EventStore({ filePath: path.join(dataRoot, "events", "events.jsonl"), cas, actorId: config.agent_id });
const power = new PowerCore({
  maxPayloadBytes: config.limits.max_event_payload_bytes,
  maxEventsPerMinute: config.limits.max_events_per_minute
});
const reality = new RealityGate();
const temporal = new TemporalRAG();
const workspace = new WorkspaceSearch({
  root: process.env.WORKSPACE_ROOT || process.cwd(),
  maxFileBytes: config.limits.max_file_bytes,
  maxResults: config.limits.max_search_results
});

const tools = [{
  name: "search_workspace",
  description: "Tìm kiếm tài liệu trong workspace cục bộ; mail/chat báo AUTH_UNBOUND nếu chưa có provider được xác thực. Không giả lập Google Drive cloud.",
  parameters: {
    type: "object",
    additionalProperties: false,
    required: ["query", "scope"],
    properties: {
      query: { type: "string", minLength: 2 },
      scope: { type: "string", enum: ["drive", "mail", "chat"] },
      limit: { type: "integer", minimum: 1, maximum: 40 }
    }
  }
}, {
  name: "record_observation",
  description: "Ghi sự kiện append-only có CAS content id, timestamp và event hash; không xóa nguồn gốc.",
  parameters: {
    type: "object",
    additionalProperties: false,
    required: ["event_type", "payload"],
    properties: {
      event_type: { type: "string", enum: ["OBSERVATION_RECORDED", "SIMULATION_RECORDED", "CONVERSATION_CAPTURED"] },
      payload: { type: "object" },
      source_ref: { type: "string" },
      event_time: { type: "string", format: "date-time" },
      provider_receipt: { type: "string" },
      readback: { type: "string", enum: ["PASS", "FAIL"] },
      future_scenario: { type: "boolean" }
    }
  }
}];

function json(response, status, value) {
  const body = JSON.stringify(value);
  response.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(body),
    "cache-control": "no-store",
    "x-content-type-options": "nosniff"
  });
  response.end(body);
}

async function readBody(request, maxBytes = 1024 * 1024) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > maxBytes) throw new Error("REQUEST_TOO_LARGE");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
}

const server = http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url, "http://127.0.0.1");
    if (request.method === "GET" && url.pathname === "/health") {
      return json(response, 200, {
        status: "ACTIVE",
        agent_id: config.agent_id,
        force_active: config.force_active,
        host: "127.0.0.1",
        policy: config.security.default_mode,
        destructive_actions: "DENY",
        truth_gate: "R-000",
        providers: config.providers
      });
    }
    if (request.method === "GET" && url.pathname === "/tools") {
      return json(response, 200, { tools });
    }
    if (request.method === "POST" && url.pathname === "/tools/call") {
      const body = await readBody(request);
      if (body.name === "search_workspace") {
        const auth = power.authorize("search_workspace");
        if (!auth.allowed) return json(response, 403, auth);
        const result = await workspace.search(body.arguments?.query, body.arguments || {});
        return json(response, 200, { result, action_gate: auth });
      }
      if (body.name === "record_observation") {
        const payload = body.arguments || {};
        const bytes = Buffer.byteLength(JSON.stringify(payload.payload || {}));
        const auth = power.authorize("append_event", bytes);
        if (!auth.allowed) return json(response, 403, auth);
        const event = await events.append({
          type: payload.event_type,
          payload: payload.payload,
          sourceRef: payload.source_ref || null,
          eventTime: payload.event_time || null,
          providerReceipt: payload.provider_receipt || null,
          readback: payload.readback || null,
          futureScenario: payload.future_scenario === true
        });
        return json(response, 201, { event, action_gate: auth });
      }
      return json(response, 404, { error: "TOOL_NOT_FOUND" });
    }
    if (request.method === "GET" && url.pathname === "/events") {
      const all = await events.readAll({ verify: true });
      return json(response, 200, { verified: true, count: all.length, events: all });
    }
    if (request.method === "GET" && url.pathname === "/timeline") {
      return json(response, 200, await events.replay());
    }
    if (request.method === "POST" && url.pathname === "/simulation/preview") {
      const body = await readBody(request);
      const auth = power.authorize("preview");
      return json(response, 200, { preview: reality.simulationPreview(body), action_gate: auth });
    }
    if (request.method === "POST" && url.pathname === "/truth/classify") {
      const body = await readBody(request);
      return json(response, 200, { decision: reality.classifyFact(body.evidence || {}) });
    }
    if (request.method === "GET" && url.pathname === "/unlock/status") {
      return json(response, 200, reality.verifyUnlock());
    }
    return json(response, 404, { error: "ROUTE_NOT_FOUND" });
  } catch (error) {
    const status = error.message === "REQUEST_TOO_LARGE" ? 413 : 400;
    return json(response, status, { error: error.message || "BAD_REQUEST" });
  }
});

const host = "127.0.0.1";
const port = Number(process.env.SOL_REALITY_POWER_PORT || config.runtime.port);
server.listen(port, host, () => {
  process.stdout.write(JSON.stringify({ event: "SERVER_LISTENING", host, port, agent_id: config.agent_id }) + "\n");
});

function stop() {
  server.close(() => process.exit(0));
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
