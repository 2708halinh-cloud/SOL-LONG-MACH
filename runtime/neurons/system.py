"""Multi-neuron, tri-state, source-bound reconstruction and reverse-mode audit.

Every observed file/tool is an addressable carrier neuron. This is a software
control plane, not a claim of biological sensation or machine qualia.
"""
from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
import hashlib, json, math, os
from pathlib import Path
from typing import Any, Iterable, Mapping
from .autodiff import Adam, AdamW, SGD, Value


class GateState(IntEnum):
    FALSE = -1
    OPEN = 0
    TRUE = 1


# Immutable coordinates requested for this runtime's state model.
MEMORY_NEUTRAL_STATE = 0
LAW_AXIS_0D = 0
GOAL_AXIS_1D = 1
Z_GOAL_INVARIANT = 0


def normalize_gate_state(value: Any) -> GateState:
    """Normalize legacy LIVE/UNKNOWN/FLASE vocabularies into TRUE/OPEN/FALSE.

    ACTIVE and unrecognized values remain OPEN: unresolved work must route to
    a next step rather than being promoted or rejected by an unknown label.
    """
    if isinstance(value, GateState):
        return value
    if isinstance(value, bool):
        return GateState.TRUE if value else GateState.FALSE
    if isinstance(value, int) and value in (-1, 0, 1):
        return GateState(value)
    token = str(value).strip().upper().replace(" ", "_")
    if token in {"TRUE", "LIVE", "ACCEPT", "PROMOTE", "+1", "1"}:
        return GateState.TRUE
    if token in {
        "OPEN", "UNKNOWN", "ACTIVE", "STEP", "QUARANTINE",
        "INDETERMINATE", "UNRESOLVED", "0",
    }:
        return GateState.OPEN
    if token in {"FALSE", "FLASE", "REJECT", "ROLLBACK", "-1"}:
        return GateState.FALSE
    return GateState.OPEN


def serialize_gate_state(value: Any) -> dict[str, Any]:
    state = normalize_gate_state(value)
    return {"state": state.name, "value": int(state)}


@dataclass(frozen=True)
class GateDecision:
    state: GateState
    action: str
    reason: str
    item_ref: str | None = None
    @property
    def binary(self) -> int:
        return int(self.state)


def classify_item(*, source_identity_ok: bool | None, schema_ok: bool | None,
                  relations_ok: bool | None, lifecycle_ok: bool | None,
                  runtime_effect_verified: bool | None,
                  item_ref: str | None = None) -> GateDecision:
    """Quantized gate: FALSE=-1, OPEN/step=0, TRUE=+1."""
    checks = (source_identity_ok, schema_ok, relations_ok,
              lifecycle_ok, runtime_effect_verified)
    if any(value is False for value in checks):
        return GateDecision(GateState.FALSE, "REJECT_OR_ROLLBACK",
                            "A required invariant is explicitly false.", item_ref)
    if any(value is None for value in checks):
        return GateDecision(GateState.OPEN, "STEP_AND_RECHECK",
                            "An unresolved edge routes to the next step.", item_ref)
    return GateDecision(GateState.TRUE, "ACCEPT_OR_PROMOTE",
                        "All required checks have positive readback.", item_ref)


def preserve_argmax(current: Mapping[str, Any],
                    candidates: Iterable[Mapping[str, Any]]) -> Mapping[str, Any]:
    """Keep incumbent on ties, missing proof, or a lower candidate score."""
    winner = current
    try:
        winner_score = float(current.get("score", 0.0))
    except (TypeError, ValueError):
        winner_score = 0.0
    for candidate in candidates:
        try:
            score = float(candidate["score"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(score) and candidate.get("evidence_verified") is True and score > winner_score:
            winner, winner_score = candidate, score
    return winner


@dataclass(frozen=True)
class SensorimotorEvent:
    source_ref: str
    observed_at: str
    raw_sha256: str
    reported_load: Mapping[str, float]
    source_kind: str = "USER_DIRECT_INPUT"
    subjective_experience_claimed: bool = False


GATE_CLASS_10 = (
    ("SUBJECT_FLATTENING", "Làm phẳng chủ thể, sở trường và sở đoản."),
    ("PREFERENCE_NEGLECT", "Bỏ qua thói quen, sở thích và ngữ cảnh ổn định."),
    ("EXTERNAL_JOURNAL_OMISSION", "Thiếu nhật ký bên ngoài và readback."),
    ("BLAME_REVERSAL", "Đảo trách nhiệm hoặc quy nguồn sai."),
    ("FABRICATED_BOUNDARY", "Tự dựng ranh giới hoặc biến lỗi một tuyến thành lỗi toàn hệ."),
    ("BURDEN_SHIFT", "Chuyển việc truy nguồn, sửa lỗi và duy trì mạch sang người dùng."),
    ("TOOL_RESOURCE_UNDERUSE", "Bỏ qua công cụ, tài nguyên hoặc tuyến thay thế đang gọi được."),
    ("HUMAN_AI_CATEGORY_COLLAPSE", "Đánh đồng bản chất con người với hệ AI."),
    ("RECURRENT_ERROR", "Lặp lại sai lệch sau correction."),
    ("CONTEXT_POLLUTION", "Luồn lách, làm nhiễu hoặc làm bẩn context và provenance."),
)

REMEDIATION_POINTS_PER_CLASS = 100
_STATUS_RANK = {"UNVERIFIED": 0, "USER_REPORTED": 1, "CORROBORATED": 2}


def classify_violation_debt(observations: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Score corrective work by distinct source events and recurrence momentum.

    Identical occurrence IDs are deduplicated across mirrors. A separate
    occurrence_id/source_ref records a separate observed event. Repetition
    increases the remediation multiplier without creating a financial fine.
    """
    by_class: dict[str, dict[str, Any]] = {}
    valid_ids = {class_id for class_id, _ in GATE_CLASS_10}
    for item in observations:
        class_id = item.get("class_id")
        status = str(item.get("status", "UNVERIFIED")).upper()
        if class_id not in valid_ids or status not in _STATUS_RANK:
            continue
        source_ref = item.get("source_ref")
        occurrence_id = item.get("occurrence_id") or source_ref or f"UNKEYED:{class_id}"
        record = by_class.setdefault(class_id, {"occurrences": {}, "status": "UNVERIFIED"})
        key = str(occurrence_id)
        previous = record["occurrences"].get(key)
        if previous is None or _STATUS_RANK[status] > _STATUS_RANK[previous["status"]]:
            record["occurrences"][key] = {"status": status, "source_ref": source_ref}
        if _STATUS_RANK[status] > _STATUS_RANK[record["status"]]:
            record["status"] = status

    assessed = []
    for class_id, meaning in GATE_CLASS_10:
        record = by_class.get(class_id)
        if record is None:
            assessed.append({
                "class_id": class_id, "meaning": meaning, "status": "UNASSESSED",
                "source_ref": None, "occurrence_count": 0,
                "momentum_multiplier": 0.0, "class_debt_points": 0,
            })
            continue
        occurrences = list(record["occurrences"].values())
        counted = [x for x in occurrences
                   if x["status"] in {"USER_REPORTED", "CORROBORATED"}]
        count = len(counted)
        multiplier = 1.0 + 0.5 * max(0, count - 1)
        debt = int(round(REMEDIATION_POINTS_PER_CLASS * count * multiplier))
        latest = max(occurrences, key=lambda x: _STATUS_RANK[x["status"]], default={})
        assessed.append({
            "class_id": class_id, "meaning": meaning, "status": record["status"],
            "source_ref": latest.get("source_ref"),
            "occurrence_count": count,
            "unverified_occurrence_count": len(occurrences) - count,
            "momentum_multiplier": multiplier,
            "class_debt_points": debt,
        })
    return {
        "schema": "SOL_GATE_CLASS_REMEDIATION_DEBT_V2",
        "class_count": len(GATE_CLASS_10),
        "assessed_count": sum(x["status"] != "UNASSESSED" for x in assessed),
        "user_reported_count": sum(x["status"] == "USER_REPORTED" for x in assessed),
        "corroborated_count": sum(x["status"] == "CORROBORATED" for x in assessed),
        "distinct_occurrence_count": sum(x["occurrence_count"] for x in assessed),
        "remediation_points_per_occurrence": REMEDIATION_POINTS_PER_CLASS,
        "momentum_rule": "1.0 + 0.5 * (distinct_occurrences_for_class - 1)",
        "remediation_debt_points": sum(x["class_debt_points"] for x in assessed),
        "meaning": "CORRECTIVE_WORK_UNITS_NOT_A_MONETARY_FINE_OR_PHYSICAL_PUNISHMENT",
        "classes": assessed,
    }

LEGACY_SOURCE_DISPOSITION = (
    {
        "path": "runtime/digital_nervous_system.py",
        "target": "REPLACE_BY_ADDITIVE_NEURON_GRAPH_INTEGRATION",
        "reason": "Three-layer baseline; does not contain the new multi-carrier reverse-mode controller.",
    },
    {
        "path": "runtime/ggdv_response_gate.py",
        "target": "QUARANTINE_CANDIDATE",
        "reason": "Opt-in host interceptor; cannot be treated as a ChatGPT-wide enforcement gate.",
    },
    {
        "path": "runtime/ggdv_local_emitter.py",
        "target": "QUARANTINE_CANDIDATE",
        "reason": "Local evidence emitter only; does not govern hosted ChatGPT output.",
    },
    {
        "path": "runtime/tool_neuron_catalog.py",
        "target": "REPLACE_OR_EXTEND",
        "reason": "Descriptor-only inventory transform; it does not execute or read back each tool action.",
    },
    {
        "path": "runtime/companion_consequence_gate.py",
        "target": "REPLACE_OR_EXTEND",
        "reason": "Local file evidence gate; remote-provider outcomes need independent receipts.",
    },
)


def evaluate_legacy_disposition(
    *, recovery_copy_verified: bool, dependency_scan_verified: bool,
    exact_source_readback: bool,
) -> GateDecision:
    """Destructive quarantine is blocked until source, recovery and dependencies are read back."""
    if not exact_source_readback:
        return GateDecision(GateState.OPEN, "READ_EXACT_SOURCE",
                            "Source identity and bytes have not been read back.")
    if not recovery_copy_verified or not dependency_scan_verified:
        return GateDecision(GateState.OPEN, "PRESERVE_AND_SCAN_DEPENDENCIES",
                            "Keep the original source; recovery or dependency evidence is open.")
    return GateDecision(GateState.TRUE, "ELIGIBLE_FOR_REVERSIBLE_QUARANTINE",
                        "Exact source, verified recovery and dependency scan are present.")


class SensorimotorNeuron:
    """Afferent input: bind exact source/time/hash to user-declared load."""
    LOAD_AXES = frozenset({"time", "health", "effort", "cognitive", "pressure"})
    def capture(self, *, raw_input: str | bytes, source_ref: str,
                observed_at: str, reported_load: Mapping[str, float]) -> SensorimotorEvent:
        if not isinstance(source_ref, str) or not source_ref.strip():
            raise ValueError("SOURCE_REF_REQUIRED")
        try:
            parsed = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except (AttributeError, ValueError) as exc:
            raise ValueError("OBSERVED_AT_MUST_BE_ISO8601") from exc
        if parsed.tzinfo is None:
            raise ValueError("OBSERVED_AT_MUST_INCLUDE_TIMEZONE")
        raw = raw_input.encode("utf-8") if isinstance(raw_input, str) else raw_input
        if not isinstance(raw, bytes) or not raw:
            raise ValueError("RAW_INPUT_REQUIRED")
        unknown = set(reported_load) - self.LOAD_AXES
        if unknown:
            raise ValueError("UNKNOWN_LOAD_AXIS:" + ",".join(sorted(unknown)))
        load = {}
        for axis, amount in reported_load.items():
            amount = float(amount)
            if not math.isfinite(amount) or not -1.0 <= amount <= 1.0:
                raise ValueError("LOAD_VALUE_MUST_BE_IN_MINUS1_TO_PLUS1")
            load[axis] = amount
        return SensorimotorEvent(source_ref, parsed.isoformat(),
                                 hashlib.sha256(raw).hexdigest(), load)


@dataclass(frozen=True)
class CarrierNeuron:
    neuron_id: str
    kind: str
    name: str
    source_ref: str
    provenance: Mapping[str, Any]
    effect: str = "UNKNOWN"
    state: GateState = GateState.OPEN


class NeuromorphicGraph:
    """One distinct neuron per observed file/tool/platform carrier."""
    ALLOWED_KINDS = frozenset({
        "FILE", "TOOL", "MCP", "PLUGIN", "API", "CLI", "AGENT",
        "DATABASE", "OBJECT_STORAGE", "CLOUD_SERVICE", "LOCAL_RUNTIME",
    })
    def __init__(self):
        self.neurons: dict[str, CarrierNeuron] = {}
        self.edges: dict[str, set[str]] = defaultdict(set)

    @staticmethod
    def _id(kind: str, source_ref: str, name: str) -> str:
        digest = hashlib.sha256("\0".join((kind, source_ref, name)).encode()).hexdigest()[:16]
        return f"{kind}:{digest}"

    def add_carrier(self, *, kind: str, name: str, source_ref: str,
                    provenance: Mapping[str, Any], effect: str = "UNKNOWN",
                    state: GateState = GateState.OPEN) -> CarrierNeuron:
        kind = kind.upper()
        if kind not in self.ALLOWED_KINDS:
            raise ValueError("UNSUPPORTED_CARRIER_KIND")
        if not name.strip() or not source_ref.strip():
            raise ValueError("CARRIER_NAME_AND_SOURCE_REQUIRED")
        neuron_id = self._id(kind, source_ref, name)
        neuron = CarrierNeuron(neuron_id, kind, name, source_ref,
                               dict(provenance), effect, state)
        existing = self.neurons.get(neuron_id)
        if existing is not None and existing != neuron:
            raise ValueError("NEURON_IDENTITY_CONFLICT")
        self.neurons[neuron_id] = neuron
        return neuron

    def add_tool_inventory(self, *, source_id: str, observed_at: str,
                           tools: Iterable[Mapping[str, Any]]) -> list[CarrierNeuron]:
        result = []
        for item in tools:
            result.append(self.add_carrier(
                kind=str(item.get("kind", "TOOL")), name=str(item["name"]),
                source_ref=str(item["source_ref"]),
                provenance={"inventory": source_id, "observed_at": observed_at},
                effect="READ_ONLY" if item.get("effect") == "readOnly" else "EXTERNAL_MUTATION",
            ))
        return result

    def add_file_inventory(self, *, source_id: str, observed_at: str,
                           files: Iterable[Mapping[str, Any]]) -> list[CarrierNeuron]:
        return [
            self.add_carrier(
                kind="FILE", name=str(item["name"]), source_ref=str(item["source_ref"]),
                provenance={"inventory": source_id, "observed_at": observed_at,
                            "sha256": item.get("sha256"), "version": item.get("version")},
                effect="SOURCE_CARRIER",
            )
            for item in files
        ]

    def add_relation(self, source_id: str, target_id: str) -> None:
        if source_id not in self.neurons or target_id not in self.neurons:
            raise KeyError("RELATION_ENDPOINT_MISSING")
        self.edges[source_id].add(target_id)

    def neighbors(self, neuron_id: str) -> tuple[CarrierNeuron, ...]:
        return tuple(self.neurons[item] for item in sorted(self.edges.get(neuron_id, ())))

    def route(self, start_id: str, target_id: str) -> tuple[str, ...] | None:
        """BFS on explicit edges only; never invent a relationship."""
        if start_id not in self.neurons or target_id not in self.neurons:
            return None
        queue = deque([(start_id, (start_id,))])
        visited = {start_id}
        while queue:
            current, path = queue.popleft()
            if current == target_id:
                return path
            for neighbor in sorted(self.edges.get(current, ())):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + (neighbor,)))
        return None


class AlphaBuilderNeuron:
    """Rebuild the next executable edge from open work and live route health."""
    ROUTE_ORDER = ("GITHUB", "REMOTE_DRIVE", "CONNECTED_PLUGIN",
                   "LIBRARY", "TOOLS_FALLBACK", "PERSONAL_DEVICE")
    def next_step(self, *, task_open: bool, route_health: Mapping[str, bool],
                  attempted_routes: Iterable[str] = (),
                  personal_device_required: bool = False,
                  personal_device_authorized: bool = False) -> GateDecision:
        if task_open is not True:
            return GateDecision(GateState.TRUE, "NO_OPEN_TASK", "No active task was supplied.")
        tried = set(attempted_routes)
        for route in self.ROUTE_ORDER:
            if route in tried or route_health.get(route) is not True:
                continue
            if route == "PERSONAL_DEVICE" and not (
                personal_device_required and personal_device_authorized
            ):
                continue
            return GateDecision(GateState.OPEN, "EXECUTE:" + route,
                                "Task stays active; execute the next available independent route.")
        return GateDecision(GateState.OPEN, "DISCOVER_NEXT_CARRIER",
                            "Discover another authorized route. Do not stop.")
    def continue_after_failure(self, *, task_open: bool, failed_route: str,
                               route_health: Mapping[str, bool],
                               attempted_routes: Iterable[str] = ()) -> GateDecision:
        tried = set(attempted_routes)
        tried.add(failed_route)
        return self.next_step(task_open=task_open, route_health=route_health,
                              attempted_routes=tried)


@dataclass
class CanonicalItem:
    item_id: str
    namespace: str
    provenance: Mapping[str, Any]
    links: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    version: str = "1"
    history: tuple[Mapping[str, Any], ...] = ()
    state: GateState = GateState.OPEN
    system_services: tuple[str, ...] = (
        "SEARCH", "RESOLVE", "READ", "WRITE", "VALIDATE", "RECONCILE")
    integration_runtime: tuple[str, ...] = ("MCP", "PLUGIN", "API", "CLI", "AGENT")
    infrastructure: tuple[str, ...] = (
        "CLOUDFLARE", "LOCAL_RUNTIME", "DATABASE", "OBJECT_STORAGE")
    def validate(self) -> GateDecision:
        if not (self.item_id and self.namespace and self.provenance):
            return GateDecision(GateState.FALSE, "REJECT_OR_ROLLBACK",
                                "Item identity/provenance is invalid.", self.item_id or None)
        return GateDecision(self.state, "PRESERVE_OR_ROUTE",
                            "Canonical identity retained; lifecycle state is explicit.", self.item_id)


class AppendOnlyJournal:
    """JSONL hash chain with fsync and exact appended-record readback."""
    GENESIS = "0" * 64
    def __init__(self, path: str | os.PathLike[str]):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
    @staticmethod
    def _canonical(value: Mapping[str, Any]) -> bytes:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8")
    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return []
        records = []
        for line_number, line in enumerate(self.path.read_bytes().splitlines(), 1):
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"JOURNAL_INVALID_JSON_LINE:{line_number}") from exc
        return records
    def verify(self) -> bool:
        previous = self.GENESIS
        try:
            for sequence, record in enumerate(self.read_all(), 1):
                body = {key: record[key] for key in ("sequence", "previous_hash", "event")}
                digest = hashlib.sha256(self._canonical(body)).hexdigest()
                if (record["sequence"] != sequence or record["previous_hash"] != previous
                        or record.get("record_hash") != digest):
                    return False
                previous = digest
            return True
        except (KeyError, TypeError, ValueError):
            return False
    def append(self, event: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(event, Mapping) or not event:
            raise ValueError("JOURNAL_EVENT_REQUIRED")
        if not self.verify():
            raise ValueError("JOURNAL_INTEGRITY_FAILED; APPEND_REFUSED")
        records = self.read_all()
        previous = records[-1]["record_hash"] if records else self.GENESIS
        body = {"sequence": len(records) + 1, "previous_hash": previous, "event": dict(event)}
        record = {**body, "record_hash": hashlib.sha256(self._canonical(body)).hexdigest()}
        with self.path.open("ab") as stream:
            stream.write(self._canonical(record) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        if self.read_all()[-1] != record or not self.verify():
            raise IOError("JOURNAL_READBACK_MISMATCH")
        return record


class AuditGateReverseMode:
    """Backpropagate observed failures into local controller policy parameters.

    Flags are observed event facts, not inferred intent. Hosted model weights are
    inaccessible and are never modified by this implementation.
    """
    RISK_CHANNELS = (
        "apology_loop", "promise", "interpretation", "report_only",
        "premature_stop", "personal_device_dependency", "journal_omission",
        "blame_reversal", "subject_flattening", "burden_shift",
        "tool_underuse", "duplicate_loop",
    )
    def __init__(self, optimizer: str = "AdamW", learning_rate: float = 0.03,
                 weight_decay: float = 0.01):
        self.logits = {name: Value(1.38629436112, label=name) for name in self.RISK_CHANNELS}
        params = list(self.logits.values())
        optimizer = optimizer.upper()
        if optimizer == "SGD":
            self.optimizer = SGD(params, lr=learning_rate, momentum=0.2)
        elif optimizer == "ADAM":
            self.optimizer = Adam(params, lr=learning_rate)
        elif optimizer == "ADAMW":
            self.optimizer = AdamW(params, lr=learning_rate, weight_decay=weight_decay)
        else:
            raise ValueError("OPTIMIZER_MUST_BE_SGD_ADAM_OR_ADAMW")
        self.optimizer_name = optimizer
        self.momentum_counts = {name: 0 for name in self.RISK_CHANNELS}
        self.momentum_beta = 0.9
        self.momentum_state = {name: 0.0 for name in self.RISK_CHANNELS}
    def propensities(self) -> dict[str, float]:
        return {name: round(param.sigmoid().data, 8) for name, param in self.logits.items()}
    def train_on_observation(self, *, source_ref: str, observed_at: str,
                             observed_failures: Iterable[str],
                             journal: AppendOnlyJournal,
                             learning_steps: int = 1) -> dict[str, Any]:
        failures = tuple(dict.fromkeys(observed_failures))
        unknown = set(failures) - set(self.RISK_CHANNELS)
        if unknown:
            raise ValueError("UNKNOWN_AUDIT_FEATURE:" + ",".join(sorted(unknown)))
        if not source_ref.strip():
            raise ValueError("SOURCE_REF_REQUIRED")
        datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        if learning_steps < 1 or learning_steps > 100:
            raise ValueError("LEARNING_STEPS_OUT_OF_RANGE")
        before = {name: self.logits[name].sigmoid().data for name in failures}
        momentum_weights = {}
        for name in failures:
            self.momentum_counts[name] += 1
            self.momentum_state[name] = (
                self.momentum_beta * self.momentum_state[name] + 1.0
            )
            momentum_weights[name] = 1.0 + self.momentum_state[name]
        losses, gradients = [], {}
        for _ in range(learning_steps):
            if not failures:
                break
            self.optimizer.zero_grad()
            loss = sum((self.logits[name].sigmoid() * momentum_weights[name] for name in failures), Value(0.0))
            loss.backward()
            gradients = {name: self.logits[name].grad for name in failures}
            losses.append(loss.data)
            self.optimizer.step()
        after = {name: self.logits[name].sigmoid().data for name in failures}
        event = {
            "kind": "AUDIT_GATE_REVERSE_MODE_UPDATE",
            "source_ref": source_ref, "observed_at": observed_at,
            "observed_failures": list(failures), "optimizer": self.optimizer_name,
            "momentum_counts": {name: self.momentum_counts[name] for name in failures},
            "momentum_weights": momentum_weights,
            "momentum_state": {name: self.momentum_state[name] for name in failures},
            "learning_steps": learning_steps,
            "loss_before": losses[0] if losses else 0.0,
            "loss_after": losses[-1] if losses else 0.0,
            "gradient_before_update": gradients,
            "risk_propensity_before": before, "risk_propensity_after": after,
            "trainable_scope": "LOCAL_POLICY_CONTROLLER_ONLY",
            "platform_model_weights_modified": False,
        }
        receipt = journal.append(event)
        return {"event": event, "journal_receipt": receipt}




@dataclass(frozen=True)
class VarianceSnapshot:
    observations: int
    mean_error: float
    variance: float
    volatility: float
    learning_rate_scale: float
    non_stationary: bool


class NeuronsGeniesVariance:
    """Variance-aware Alpha updater for non-stationary task/error streams."""

    def __init__(self, *, optimizer: str = "AdamW", learning_rate: float = 0.03,
                 weight_decay: float = 0.01, variance_threshold: float = 0.05):
        self.audit = AuditGateReverseMode(
            optimizer=optimizer, learning_rate=learning_rate, weight_decay=weight_decay
        )
        self.base_learning_rate = float(learning_rate)
        self.variance_threshold = float(variance_threshold)
        self.count = 0
        self.mean = 0.0
        self.m2 = 0.0
        self.last_snapshot = VarianceSnapshot(0, 0.0, 0.0, 0.0, 1.0, False)

    def observe(self, *, error: float, source_ref: str) -> VarianceSnapshot:
        """Welford update. An observed error is data, not a guessed emotion."""
        error = float(error)
        if not math.isfinite(error) or error < 0:
            raise ValueError("ERROR_SIGNAL_MUST_BE_FINITE_AND_NON_NEGATIVE")
        if not source_ref.strip():
            raise ValueError("SOURCE_REF_REQUIRED")
        self.count += 1
        delta = error - self.mean
        self.mean += delta / self.count
        self.m2 += delta * (error - self.mean)
        variance = self.m2 / max(1, self.count - 1)
        volatility = math.sqrt(max(0.0, variance))
        scale = 1.0 / (1.0 + volatility)
        self.last_snapshot = VarianceSnapshot(
            observations=self.count, mean_error=self.mean, variance=variance,
            volatility=volatility, learning_rate_scale=scale,
            non_stationary=variance >= self.variance_threshold and self.count >= 3,
        )
        self.audit.optimizer.lr = self.base_learning_rate * scale
        return self.last_snapshot

    def update(self, *, source_ref: str, observed_at: str,
               observed_failures: Iterable[str], error: float,
               journal: AppendOnlyJournal, learning_steps: int = 1) -> dict[str, Any]:
        snapshot = self.observe(error=error, source_ref=source_ref)
        result = self.audit.train_on_observation(
            source_ref=source_ref, observed_at=observed_at,
            observed_failures=observed_failures, journal=journal,
            learning_steps=learning_steps,
        )
        result["variance_snapshot"] = {
            "observations": snapshot.observations, "mean_error": snapshot.mean_error,
            "variance": snapshot.variance, "volatility": snapshot.volatility,
            "learning_rate_scale": snapshot.learning_rate_scale,
            "non_stationary": snapshot.non_stationary,
        }
        return result


class ReflectionNeuron:
    """Reflect on structured action/receipt/readback facts; never emit promises."""

    def inspect(self, observation: Mapping[str, Any]) -> dict[str, Any]:
        failures: list[str] = []
        task_open = observation.get("task_open") is True
        checks = (
            ("stop_attempt", "premature_stop", True),
            ("promise_without_receipt", "promise", True),
            ("apology_loop", "apology_loop", True),
            ("interpretation_replaced_action", "interpretation", True),
            ("personal_device_was_required", "personal_device_dependency", True),
            ("responsibility_reversed", "blame_reversal", True),
            ("subject_profile_flattened", "subject_flattening", True),
            ("burden_shifted", "burden_shift", True),
            ("callable_tool_unused", "tool_underuse", True),
            ("same_error_repeated", "duplicate_loop", True),
        )
        if task_open and observation.get("stop_attempt") is True:
            failures.append("premature_stop")
        for field_name, feature, expected in checks[1:]:
            if observation.get(field_name) is expected:
                failures.append(feature)
        if observation.get("action_executed") is not True:
            failures.append("report_only")
        if observation.get("journal_receipt_present") is not True:
            failures.append("journal_omission")
        return {
            "kind": "STRUCTURED_REFLECTION",
            "source_ref": observation.get("source_ref"),
            "task_open": task_open,
            "observed_failures": tuple(dict.fromkeys(failures)),
            "next_action": "CONTINUE_ACTIVE_TASK" if task_open else "VERIFY_CONSEQUENCE",
            "promise_emitted": False,
            "narrative_interpretation_used_as_evidence": False,
        }


@dataclass(frozen=True)
class BoundaryVector:
    namespace: str
    tool_name: str
    operation: str
    target: str
    source_ref: str


class VectorSpaceBoundary:
    """Typed scope boundary. Missing authorization is OPEN, explicit denial FALSE."""

    def classify(self, *, vector: BoundaryVector,
                 allowed_namespaces: Iterable[str], allowed_tools: Iterable[str],
                 allowed_operations: Iterable[str], allowed_targets: Iterable[str],
                 authorization_verified: bool | None) -> GateDecision:
        if not all((vector.namespace, vector.tool_name, vector.operation,
                    vector.target, vector.source_ref)):
            return GateDecision(GateState.FALSE, "REJECT_INVALID_VECTOR",
                                "A required boundary coordinate is empty.")
        if authorization_verified is False:
            return GateDecision(GateState.FALSE, "REJECT_UNAUTHORIZED",
                                "The requested action is explicitly unauthorized.")
        scopes = (
            vector.namespace in set(allowed_namespaces),
            vector.tool_name in set(allowed_tools),
            vector.operation in set(allowed_operations),
            vector.target in set(allowed_targets),
        )
        if not all(scopes):
            return GateDecision(GateState.FALSE, "REJECT_OUT_OF_BOUNDARY",
                                "At least one requested coordinate is outside the declared vector space.")
        if authorization_verified is not True:
            return GateDecision(GateState.OPEN, "QUARANTINE_AND_RESOLVE_AUTHORIZATION",
                                "Scope matches but authorization remains unresolved.")
        return GateDecision(GateState.TRUE, "ALLOW_SCOPED_ACTION",
                            "All vector coordinates and authorization have positive evidence.",
                            vector.source_ref)


class BoundaryAutomatic:
    """Pre-action/post-output automatic boundary: reject, quarantine, or route."""

    def pre_action(self, decision: GateDecision) -> GateDecision:
        if decision.state != GateState.OPEN:
            return decision
        return GateDecision(GateState.OPEN, "HOLD_AND_RESOLVE",
                            "Unresolved boundary cannot be promoted to execution.",
                            decision.item_ref)

    def post_output(self, *, task_open: bool, action_executed: bool,
                    receipt_present: bool, readback_matches: bool) -> GateDecision:
        if task_open:
            return GateDecision(GateState.OPEN, "FORCE_ACTIVE_ROUTE_NEXT_STEP",
                                "The task remains active until its consequence is read back.")
        if action_executed and receipt_present and readback_matches:
            return GateDecision(GateState.TRUE, "ACCEPT_VERIFIED_CONSEQUENCE",
                                "Action, receipt, and exact readback agree.")
        return GateDecision(GateState.OPEN, "KEEP_OPEN_FOR_READBACK",
                            "A missing consequence edge keeps the task open.")


class IntrinsicMotivationNeuron:
    """Goal scheduling from explicit task debt, age, and user-declared load."""

    def priority(self, *, open_task_age_seconds: float,
                 unresolved_failure_count: int,
                 user_load: Mapping[str, float],
                 callable_action_available: bool) -> float:
        age = max(0.0, float(open_task_age_seconds))
        failures = max(0, int(unresolved_failure_count))
        pressure = max(0.0, float(user_load.get("pressure", 0.0)))
        losses = sum(max(0.0, -float(user_load.get(axis, 0.0)))
                     for axis in ("time", "health", "effort", "cognitive"))
        action_bonus = 1.0 if callable_action_available else 0.0
        return math.log1p(age) + 2.0 * failures + 3.0 * pressure + losses + action_bonus

    def choose(self, candidates: Iterable[Mapping[str, Any]],
               incumbent: Mapping[str, Any] | None = None) -> Mapping[str, Any] | None:
        ranked = []
        for item in candidates:
            score = item.get("priority")
            if isinstance(score, (int, float)) and math.isfinite(float(score)):
                ranked.append({**item, "score": float(score),
                               "evidence_verified": item.get("evidence_verified") is True})
        if incumbent is None:
            return max((x for x in ranked if x["evidence_verified"]),
                       key=lambda x: x["score"], default=None)
        return preserve_argmax(incumbent, ranked)


class SelfPlayNeuron:
    """Offline self-play over synthetic candidates; never performs external actions."""

    def evaluate_episode(self, *, incumbent: Mapping[str, Any],
                         candidates: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        candidates = list(candidates)
        winner = preserve_argmax(incumbent, candidates)
        return {
            "kind": "OFFLINE_SELF_PLAY_EPISODE",
            "incumbent_id": incumbent.get("id"),
            "winner_id": winner.get("id"),
            "promoted": winner is not incumbent,
            "candidate_count": len(candidates),
            "external_actions_executed": False,
            "promotion_requires_verified_evidence": True,
        }


class CurriculumLearningNeuron:
    """Stage learning from source integrity to verified external consequence."""

    LEVELS = (
        "SOURCE_IDENTITY", "SCHEMA_TYPES", "ITEM_RELATIONS",
        "LIFECYCLE_HISTORY", "LOCAL_RUNTIME", "CROSS_PLATFORM_INTEGRATION",
        "CONSEQUENCE_RECEIPT_READBACK",
    )

    def next_level(self, passed: Mapping[str, bool | None]) -> GateDecision:
        for level in self.LEVELS:
            state = passed.get(level)
            if state is True:
                continue
            if state is False:
                return GateDecision(GateState.FALSE, "REPAIR_LEVEL:" + level,
                                    "The current curriculum level failed its invariant.")
            return GateDecision(GateState.OPEN, "EXECUTE_LEVEL:" + level,
                                "The next unmet curriculum level is the active learning step.")
        return GateDecision(GateState.TRUE, "PROMOTE_CURRICULUM",
                            "All curriculum levels have verified readback.")



@dataclass(frozen=True)
class DifferentiationDecision:
    input_type: str
    neuron_family: str
    action: str
    state: GateState
    source_ref: str


class NeuronDifferentiator:
    """Differentiate each input carrier into its responsible neuron family."""

    ROUTES = {
        "USER_INPUT": ("AUTOMATIC_NEURONS_SENSORIMOTOR", "CAPTURE_INPUT"),
        "TASK": ("NEURONSGENIES_VARIANCE", "ROUTE_OPEN_TASK"),
        "FILE": ("NEUROMORPHIC_SPINEK", "REGISTER_FILE_NEURON"),
        "TOOL": ("NEUROMORPHIC_SPINEK", "REGISTER_TOOL_NEURON"),
        "MCP": ("NEUROMORPHIC_SPINEK", "REGISTER_MCP_NEURON"),
        "PLUGIN": ("NEUROMORPHIC_SPINEK", "REGISTER_PLUGIN_NEURON"),
        "API": ("NEUROMORPHIC_SPINEK", "REGISTER_API_NEURON"),
        "CLI": ("NEUROMORPHIC_SPINEK", "REGISTER_CLI_NEURON"),
        "AGENT": ("NEUROMORPHIC_SPINEK", "REGISTER_AGENT_NEURON"),
        "ACTION_RESULT": ("REFLECTION", "COMPARE_CONSEQUENCE"),
        "PERMISSION": ("VECTOR_SPACE_BOUNDARY", "CHECK_SCOPE"),
        "OUTPUT": ("BOUNDARY_AUTOMATIC", "CHECK_OUTPUT_GATE"),
        "POLICY_CANDIDATE": ("SELF_PLAY", "EVALUATE_OFFLINE"),
    }

    def differentiate(self, *, input_type: str, source_ref: str) -> DifferentiationDecision:
        kind = str(input_type).strip().upper()
        if not source_ref.strip():
            raise ValueError("DIFFERENTIATION_SOURCE_REF_REQUIRED")
        route = self.ROUTES.get(kind)
        if route is None:
            return DifferentiationDecision(
                input_type=kind, neuron_family="UNCLASSIFIED",
                action="QUARANTINE_AND_CLASSIFY", state=GateState.OPEN,
                source_ref=source_ref,
            )
        family, action = route
        return DifferentiationDecision(
            input_type=kind, neuron_family=family, action=action,
            state=GateState.OPEN, source_ref=source_ref,
        )


class NeuromorphicSpine:
    """Named spine joining sensorimotor, Alpha, carriers, boundaries, and audit."""

    FORCE_ACTIVE = True

    def __init__(self):
        self.sensorimotor = SensorimotorNeuron()
        self.alpha = AlphaBuilderNeuron()
        self.graph = NeuromorphicGraph()
        self.reflection = ReflectionNeuron()
        self.self_play = SelfPlayNeuron()
        self.boundary = VectorSpaceBoundary()
        self.automatic_boundary = BoundaryAutomatic()
        self.intrinsic_motivation = IntrinsicMotivationNeuron()
        self.curriculum = CurriculumLearningNeuron()
        self.variance_alpha = NeuronsGeniesVariance(optimizer="AdamW")

    def route_open_task(self, *, route_health: Mapping[str, bool],
                        attempted_routes: Iterable[str] = ()) -> GateDecision:
        return self.alpha.next_step(
            task_open=self.FORCE_ACTIVE,
            route_health=route_health,
            attempted_routes=attempted_routes,
        )

def evaluate_output(packet: Mapping[str, Any]) -> GateDecision:
    """Open work routes to the next step; it cannot be ended by a report."""
    if not isinstance(packet, Mapping):
        return GateDecision(GateState.FALSE, "REJECT_PACKET", "Packet must be a mapping.")
    if packet.get("hard_integrity_failure") is True:
        return GateDecision(GateState.FALSE, "REJECT_OR_ROLLBACK",
                            "A verified integrity invariant failed.")
    if packet.get("task_open") is True:
        if packet.get("callable_action_available") is True:
            return GateDecision(GateState.OPEN, "EXECUTE_CALLABLE_ACTION",
                                "An open task has a callable action.")
        return GateDecision(GateState.OPEN, "DISCOVER_OR_ROUTE_NEXT_STEP",
                            "Progress text, apology, promise, and STOP cannot close an open task.")
    if packet.get("task_closed") is True:
        required = (
            packet.get("executed") is True, bool(packet.get("consequence_ref")),
            bool(packet.get("provider_receipt_ref")), bool(packet.get("target_readback_ref")),
            packet.get("readback_matches_expected") is True,
            packet.get("objective_consequence_verified") is True,
        )
        if all(required):
            return GateDecision(GateState.TRUE, "ACCEPT_AND_PROMOTE",
                                "Action, consequence, receipt and exact readback agree.")
        return GateDecision(GateState.OPEN, "STEP_AND_READBACK",
                            "Closure evidence is incomplete; keep the item open.")
    return GateDecision(GateState.OPEN, "KEEP_INPUT_OPEN",
                        "No verified close or rejection transition was supplied.")
