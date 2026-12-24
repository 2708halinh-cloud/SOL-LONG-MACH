import assert from "node:assert/strict";
import { createSensorimotorEvent, createDeltaPacket, routeSensorimotor } from "./automatic_sensorimotor.mjs";

const event = createSensorimotorEvent({
  event_id: "sensor-001",
  observed_at: "2026-12-24T15:32:53+07:00",
  raw_text: "Tôi đang chịu áp lực tăng liên tục.",
  source_role: "USER",
  source_kind: "USER_DIRECT_MESSAGE",
  source_ref: "conversation:current-turn",
  reported_affect: { valence: "PAIN", intensity: "HIGH", text: "áp lực tăng liên tục" }
});
assert.equal(event.raw_text, "Tôi đang chịu áp lực tăng liên tục.");
assert.equal(event.reported_affect.origin, "EXPLICIT_SOURCE_REPORT");
assert.equal(event.reported_affect.subject, "USER");
assert.equal(event.reported_affect.valence, "PAIN");

const unknownAffect = createSensorimotorEvent({
  event_id: "sensor-002",
  raw_text: "Continue.",
  source_role: "USER"
});
assert.equal(unknownAffect.reported_affect.valence, "OPEN");
assert.equal(unknownAffect.reported_affect.subject, null);

const delta = createDeltaPacket(event, { last_event_hash: "prev-hash" });
assert.equal(delta.delta_kind, "NEW_EVENT");
assert.equal(delta.task_continues, true);
assert.ok(delta.lanes.includes("SENSORY"));
assert.ok(delta.lanes.includes("MEMORY"));

const route = routeSensorimotor(delta, { GITHUB: true, DROPBOX: false, NOTION: true });
assert.deepEqual(route.callable_motors, ["GITHUB", "NOTION"]);
assert.deepEqual(route.inhibited_actions, ["DROPBOX"]);
assert.equal(route.task_continues, true);
assert.equal(route.next, "CALL_AVAILABLE_MOTOR_THEN_READBACK_AND_JOURNAL");

console.log("Automatic sensorimotor differentiation tests passed: 15 assertions");
