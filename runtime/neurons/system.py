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
        digest = hashlib.sha256("\\0".join((kind, source_ref, name)).encode()).hexdigest()[:16]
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
            stream.write(self._canonical(record) + b"\\n")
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
        losses, gradients = [], {}
        for _ in range(learning_steps):
            if not failures:
                break
            self.optimizer.zero_grad()
            loss = sum((self.logits[name].sigmoid() for name in failures), Value(0.0))
            loss.backward()
            gradients = {name: self.logits[name].grad for name in failures}
            losses.append(loss.data)
            self.optimizer.step()
        after = {name: self.logits[name].sigmoid().data for name in failures}
        event = {
            "kind": "AUDIT_GATE_REVERSE_MODE_UPDATE",
            "source_ref": source_ref, "observed_at": observed_at,
            "observed_failures": list(failures), "optimizer": self.optimizer_name,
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
