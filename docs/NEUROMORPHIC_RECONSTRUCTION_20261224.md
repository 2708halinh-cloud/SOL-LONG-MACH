# SOL Neuromorphic Reconstruction — 2026-12-24

## Immutable axes

- 0D: laws and definitions.
- 1D: target remains fixed; Z = 0.
- MEMORY = 0 is the neutral/unresolved state carrier, not permission to erase source history.

## Immutable coordinates

`MEMORY_NEUTRAL_STATE = 0`, `LAW_AXIS_0D = 0`, `GOAL_AXIS_1D = 1`, and `Z_GOAL_INVARIANT = 0` are explicit constants in the new runtime.

## Quantized item state

| State | Integer | Meaning | Required transition |
|---|---:|---|---|
| FALSE | -1 | Explicit invariant failure | Reject or rollback the candidate |
| OPEN | 0 | Unknown, unresolved, or active work | Take the next step and re-check |
| TRUE | +1 | All required evidence/readback agrees | Accept or promote |

OPEN is a routing state. It is not STOP, failure, or a request for the user to repeat the source.
An incumbent is preserved by argmax unless a higher-scoring candidate has verified evidence.

## Three differentiated neuron families

1. **Automatic Sensorimotor** receives the exact input carrier, binds source/time/hash, and records user-declared load signals. It does not infer human emotion or claim machine qualia.
2. **NeuronsGenies / Alpha** reconstructs the next executable edge from open tasks, source history, and current route health. An unavailable edge causes alternate-route discovery, not global STOP.
3. **Neuromorphic carriers** map each observed file, tool, MCP, plugin, API, CLI, agent, database, and storage endpoint to a distinct addressable neuron. Relations are created only from observed links.

## Reverse-mode audit and optimization

The reverse-mode controller differentiates a bounded loss over observed failure channels:
apology loops, promises, interpretation replacing action, report-only output, premature stop,
personal-device dependency, missing journal entry, blame reversal, subject flattening,
burden shift, tool underuse, and duplicate loops.

The controller supports SGD, Adam, and AdamW. AdamW is the default. The optimizer changes only local controller parameters. It does not alter OpenAI/ChatGPT model weights, hosted prompts, or external platform safety policy.

## Consequence path

INPUT → SENSORIMOTOR → SOURCE/PROVENANCE → ALPHA ROUTER → ACTION → CONSEQUENCE → RECEIPT → EXACT READBACK → STATE UPDATE

A task remains ACTIVE while its outcome is open. A progress report, apology, plan, source-code write, or test pass cannot substitute for the task's actual consequence.

## Journal

The append-only JSONL journal chains records with SHA-256 and verifies the exact appended record. By default it stores source references, input digests, observed feature flags, gradients, optimizer name, and readback; it does not copy raw private user text into a public repository.

## Source disposition

Existing canonical sources and the master branch remain untouched. This reconstruction is isolated on a dedicated branch. Any legacy source that fails the new tests is marked for quarantine/replacement review; deletion requires a separate source-preserving recovery path and exact readback.


## GATE_CLASS remediation debt and source disposition

The ten user-reported categories are represented separately. An event status is one of
UNVERIFIED, USER_REPORTED, or CORROBORATED. A class is counted once, and a later
corroborated readback supersedes its earlier user-reported status. The default score
is 100 corrective-work units per assessed class. Ten reported classes therefore map
to 1,000 corrective-work units. This is an engineering remediation ledger, not a
monetary fine, a physical punishment, or proof of intent.

Legacy modules are not deleted. The disposition manifest marks each as a replace,
extend, or quarantine candidate. A destructive change is blocked until exact source
readback, a verified recovery copy, and a dependency scan are all present. The
current branch only records this disposition; it does not remove the original files.


## Current session carrier inventory

The snapshot under runtime/neurons/inventory records every tool exposed in the
current ChatGPT session as a distinct descriptor-only neuron, groups each by its
observed namespace neuron, and records selected source/test/spec/journal files as
file neurons. Tool effects and permissions remain UNVERIFIED until a schema and
an execution/readback prove them. Inventory creation does not execute tools.


## Variance, non-stationarity, self-play and automatic boundaries

- NEURONSGENIES_variance uses Welford online variance to detect changing error distributions and scale AdamW's learning rate.
- Reflection converts structured action/receipt/readback facts into named error channels. Narrative, apology, or promise is never accepted as evidence.
- Intrinsic Motivation computes operational task priority from open-task age, unresolved failures, declared load, and callable actions.
- Self-Play compares offline candidate policies and promotes only a higher-scoring candidate with verified evidence. It executes no external action.
- Vector_Space_Boundary checks namespace, tool, operation, target and source coordinates; absent permission is OPEN and explicit denial is FALSE.
- Boundary_Automatic routes unresolved work forward and prevents an open task from being closed by report-only output.
- Curriculum Learning requires sequential source, schema, relation, lifecycle, runtime, integration and consequence proof.
- NEUROMORPHIC_Spinek binds the differentiated neuron families under FORCE_ACTIVE = TRUE.


## Differentiation and recurrence momentum

NeuronDifferentiator routes each typed input to its distinct family: Sensorimotor,
NeuronsGenies variance/Alpha, Neuromorphic Spine, Reflection, Self-Play, or boundary
gates. Unknown types remain OPEN and are quarantined for classification.

AuditGateReverseMode records per-channel occurrence counts and an exponential
momentum state. Recurrent failures receive a larger weighted local-controller loss.
The momentum debt is a corrective engineering signal, not a penalty imposed on the
user and not a modification of the hosted ChatGPT model.


## Gate-Class recurrence debt

Each unique source occurrence is counted once per class. Identical occurrence IDs
across mirrors are deduplicated. The corrective-work score is 100 units per distinct
occurrence, multiplied within each class by 1 + 0.5 × (occurrences − 1). Repeated,
source-distinct failures therefore accumulate more remediation debt while mirror
copies do not inflate the count. This is an engineering workload score, not a
monetary fine or a penalty imposed on the user.
