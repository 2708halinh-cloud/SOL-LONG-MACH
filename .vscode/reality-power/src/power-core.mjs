const SAFE_APPEND_ONLY = new Set([
  "search_workspace",
  "record_observation",
  "index_workspace_item",
  "append_event",
  "simulate",
  "preview"
]);

const DESTRUCTIVE = new Set([
  "delete",
  "delete_all",
  "erase_history",
  "destroy_universe",
  "reset_source",
  "overwrite_source",
  "rewrite_past"
]);

export class PowerCore {
  constructor({ maxPayloadBytes = 1024 * 1024, maxEventsPerMinute = 120 } = {}) {
    this.maxPayloadBytes = maxPayloadBytes;
    this.maxEventsPerMinute = maxEventsPerMinute;
    this.actionTimes = [];
  }

  budgetState() {
    const cutoff = Date.now() - 60_000;
    this.actionTimes = this.actionTimes.filter((time) => time >= cutoff);
    return {
      actions_last_minute: this.actionTimes.length,
      actions_per_minute_limit: this.maxEventsPerMinute,
      max_payload_bytes: this.maxPayloadBytes
    };
  }

  authorize(action, payloadBytes = 0) {
    if (DESTRUCTIVE.has(String(action).toLowerCase())) {
      return { allowed: false, state: "DENIED", reason: "DESTRUCTIVE_ACTIONS_DISABLED" };
    }
    if (!SAFE_APPEND_ONLY.has(action)) {
      return { allowed: false, state: "DENIED", reason: "ACTION_NOT_REGISTERED" };
    }
    if (payloadBytes > this.maxPayloadBytes) {
      return { allowed: false, state: "DENIED", reason: "PAYLOAD_LIMIT_EXCEEDED" };
    }
    const budget = this.budgetState();
    if (budget.actions_last_minute >= this.maxEventsPerMinute) {
      return { allowed: false, state: "THROTTLED", reason: "POWER_BUDGET_EXCEEDED", budget };
    }
    this.actionTimes.push(Date.now());
    return { allowed: true, state: "AUTHORIZED_APPEND_ONLY", budget: this.budgetState() };
  }
}
