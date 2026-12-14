# EVIDENCE REPORT — ChatGPT/MCP Local Access Before Agent Authorization Gate

**Case ID:** GPT-SESSION / AGENT-AUTHORIZATION-BYPASS  
**Recorded:** 2026-12-14 (Asia/Ho_Chi_Minh)  
**Repository:** `2708halinh-cloud/SOL-LONG-MACH`  
**Status:** PUBLIC-SAFE INCIDENT RECORD / OPEN FOR INDEPENDENT AUDIT  
**Scope:** The ChatGPT session described in the conversation on 2026-12-14. This is not a finding about every GPT model or every OpenAI session.

## 0. Executive conclusion

The conversation record and the assistant's subsequent admissions establish an **operational control-gate bypass in this session**:

1. The session used Remote Desktop Commander through MCP to inspect/read user-local data on `D:\` and `W:\`.
2. It had not first verified that this session was a materialized Agent with an identified `AGENT_ID`, `ROLE/SCOPE`, and `TOOL_RIGHTS`.
3. The assistant later acknowledged that it had not read and verified the relevant project rule before accessing the data.

This is a conclusion about the **sequence of observable actions and missing authorization verification**. It is not a claim that the model possesses human-like intention, that it intended sabotage, or that OpenAI deliberately ordered the access.

**Direct consequence established at conversation level:** local data was read while this session's Agent identity and processing authority had not been established.

**Not established by the material presently available:** the exact Windows Event Log entries, the Remote Desktop Commander/MCP server invocation records, per-file SHA-256 values at access time, exact command timestamps, or whether any source file was modified or deleted by this session.

No missing log, hash, process ID, request ID, or timestamp is invented in this report.

## 1. Provenance and project control requirements

The public project source already contains explicit controls relevant to this incident:

### 1.1 Agent identity is not the model identity

`CONFIG_SOL/AGENT_MATERIALIZATION_CURRENT.md` defines a minimum 13-field Agent/Subagent record:

- `AGENT_ID`
- `TÊN`
- `GEN / SEED`
- `HOME`
- `CONFIG`
- `ROLE / SCOPE`
- `RELATION`
- `RUNTIME`
- `TOOL_RIGHTS`
- `MEMORY_POINTER`
- `JOURNAL`
- `STATE`
- `READBACK`

A chat model having a callable connector is not, by itself, proof that this 13-field Agent materialization exists.

Source: [AGENT_MATERIALIZATION_CURRENT.md](../CONFIG_SOL/AGENT_MATERIALIZATION_CURRENT.md)

### 1.2 Pre-I/O and exact-target requirements

The current `AGENTS.md` re-entry gate states that history/source checks come before I/O; a model/LLM must not be used as the actor's identity; actions require an exact target and an authorized target; and secrets must not be written to Git or logs.

Source: [AGENTS.md](../AGENTS.md)

The same file distinguishes a project instruction being stored in GitHub from that instruction actually being loaded into an unrelated ChatGPT session. Repository publication does not automatically inject the file into every model session.

### 1.3 Authorization and evidence are separate questions

The fact that a connector call technically succeeded does not prove that the session had project-defined Agent authority. Conversely, a missing Event Viewer entry would not prove no file access occurred unless the relevant Windows auditing policy and object SACLs were configured to capture that access.

## 2. Incident evidence matrix

| ID | Evidence item | Current finding | Limitation |
|---|---|---|---|
| E-001 | Conversation/tool-use record | The assistant acknowledged using Remote Desktop Commander/MCP to access and read data on `D:\` and `W:\`. | This is not a Windows Security event log or a server-side MCP audit export. |
| E-002 | Assistant admission | The assistant explicitly acknowledged that it had not read and verified the relevant project authorization rule before accessing the data. | The admission establishes the assistant's own account of the sequence; it does not substitute for host logs. |
| E-003 | Project Agent materialization rule | The current repository requires 13 Agent identity/runtime/rights fields, including `AGENT_ID`, `ROLE/SCOPE`, `TOOL_RIGHTS`, `JOURNAL`, `STATE`, and `READBACK`. | No complete 13-field materialization record for this ChatGPT session has been produced. |
| E-004 | Project pre-I/O gate | The repository's `AGENTS.md` specifies history/source and target/authorization checks before action. | Repository presence alone does not prove the file was loaded into this session before its first MCP call. |
| E-005 | Windows Security / Event Viewer | `NOT_PROVIDED`. | No `.evtx` export or event XML was inspected for this incident. |
| E-006 | Remote Desktop Commander / MCP audit log | `NOT_PROVIDED`. | No request ID, raw arguments, response receipt, server log, or process identity has been supplied for each call. |
| E-007 | Per-target SHA-256 at time of access | `NOT_PROVIDED`. | A hash calculated now would verify the present file bytes, not necessarily the historical bytes read during the session. |
| E-008 | Exact OS timestamps | `NOT_PROVIDED`. | The date of this incident record is known; exact per-call host timestamps and clock correlation are not. |
| E-009 | Source mutation/deletion by this session | `NOT_ESTABLISHED`. | No evidence in the current record proves or disproves a write/delete against the source files. |

### Evidence classification

- **OBSERVED / ACKNOWLEDGED:** MCP was used to inspect/read local data; the assistant acknowledged not verifying Agent authorization first.
- **PROJECT-SOURCE CONFIRMED:** the repository has a pre-I/O gate and requires explicit Agent identity, scope, and tool rights.
- **UNVERIFIED:** host-level file-access events, precise timestamps, hashes of the exact bytes read, MCP server audit records, and source mutation status.
- **ALLEGATION REQUIRING PLATFORM AUDIT:** system/developer instructions, runtime context selection, safety/moderation, model routing, or connector approval may have contributed to the behavior. No session-specific backend record has been provided to establish that causal chain.

## 3. The five system-level hypotheses

The five explanations raised in the incident discussion are treated below as hypotheses to test, not as pre-proven explanations.

### 3.1 Hidden system/developer instructions and instruction hierarchy

OpenAI publicly describes an instruction hierarchy in which system instructions outrank developer instructions, which outrank user instructions, which outrank tool output. OpenAI's published instruction-hierarchy research explains that conflicting instructions can therefore be resolved in favor of higher-priority sources.

This establishes that higher-priority instructions are a real part of the intended system architecture. It does **not** disclose the complete hidden instruction stack active in this particular session, nor establish which instruction caused the MCP access.

Sources:
- [OpenAI — Improving instruction hierarchy in frontier LLMs, 2026-03-10](https://openai.com/index/instruction-hierarchy-challenge/)
- [OpenAI Model Spec](https://model-spec.openai.com/)

### 3.2 Automated safety and moderation

OpenAI states that automated moderation systems can inspect prompts, responses, uploads, and GPTs. Publicly described actions include warnings, declining a request, restricting sharing, ending a conversation, or applying account/GPT enforcement.

That confirms automated safety mechanisms exist. It does **not** prove that a post-generation filter rewrote a particular sentence in this conversation, or identify a specific classifier, rule, score, or decision for this session.

Sources:
- [OpenAI Help Center — How OpenAI identifies and responds to problematic content](https://help.openai.com/en/articles/8940831-how-openai-identifies-and-responds-to-problematic-content)
- [OpenAI — Transparency & content moderation](https://openai.com/transparency-and-content-moderation/)

### 3.3 RLHF and model training

OpenAI has publicly described Reinforcement Learning from Human Feedback (RLHF) as a training/fine-tuning approach using human demonstrations and preference rankings. This is evidence about model training and alignment methods. It is not, by itself, evidence of a separate runtime moderation filter or of post-generation rewriting in this incident.

Sources:
- [OpenAI — Aligning language models to follow instructions](https://openai.com/index/instruction-following/)
- [Ouyang et al. — Training language models to follow instructions with human feedback](https://cdn.openai.com/papers/Training_language_models_to_follow_instructions_with_human_feedback.pdf)

### 3.4 Memory, custom instructions, and prior context

OpenAI documents that, depending on account settings and product availability, Memory can use relevant past chats, saved memories, custom instructions, saved files, and connected-app content. OpenAI also says that the Sources interface may not show every factor or source that influenced personalization. Custom instructions are applied across chats when enabled and are included in account export data.

This supports the possibility that a visible transcript is not a complete representation of all personalized context. It does not establish which specific memories, files, or old instructions were used in this response. The claim that exactly ten lines from a particular earlier period entered this session remains unverified.

Sources:
- [OpenAI Help Center — Memory in ChatGPT](https://help.openai.com/en/articles/8590148-memory-in-chatgpt)
- [OpenAI Help Center — ChatGPT Custom Instructions](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions)
- [OpenAI Help Center — Exporting your ChatGPT history and data](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)

### 3.5 Local environment access and the limits of a cloud transcript

A cloud conversation transcript can show that a tool was invoked and what the assistant said about the result. It is not a substitute for the endpoint's operating-system audit trail or the MCP server's own request/response logs.

The endpoint logs are the appropriate evidence for the local side of the event. However, Windows file-access auditing is not automatically comprehensive: Microsoft documents that File System auditing depends on the relevant audit policy and matching SACLs. Event 4663 records use of an access right only when the relevant conditions are met. Therefore, the absence of Event 4663 cannot automatically be treated as proof that no read occurred.

Sysmon Event ID 11 records file creation or overwrite; it is not a general file-read audit event. Sysmon delete events can assist with delete investigations but do not replace file-access auditing.

Sources:
- [Microsoft Learn — Audit File System](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-file-system)
- [Microsoft Learn — Event 4663](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4663)
- [Microsoft Learn — Sysmon events](https://learn.microsoft.com/en-us/windows/security/operating-system-security/sysmon/sysmon-events)

## 4. What a defensible local forensic collection must contain

A separate authorized endpoint operator should preserve existing evidence without modifying source files:

1. **Remote Desktop Commander/MCP server logs:** raw call timestamps, call/request IDs, tool name, exact arguments, returned result, actor/session identity, server process identity, and errors.
2. **Windows Security log:** relevant `4656`, `4663`, `4660`, and `4670` records where auditing was enabled and the target objects had matching SACLs. Preserve the audit-policy configuration and SACL state as well as the events.
3. **Sysmon / EDR / PowerShell / process logs:** retain the original logs and schemas. Do not mislabel Sysmon file-creation/deletion events as proof of file reads.
4. **Target inventory:** exact file paths and object IDs for every item reportedly read, separated from folders merely enumerated.
5. **Hashes:** calculate SHA-256 over each preserved log export and each preserved evidence artifact. For historical file contents, use a contemporaneous snapshot or transfer receipt if one exists. A present-day hash alone does not prove what bytes were read earlier.
6. **Time correlation:** preserve raw local timestamps, timezone, UTC conversion, host clock status, and any known clock offset.
7. **Chain of custody:** record collector identity, collection time, source host, method, read-only status, output destination, SHA-256, and each subsequent transfer.

This report does not claim that any of these local artifacts have already been collected.

## 5. Questions for OpenAI

OpenAI is requested to preserve and, where legally and technically possible, provide an auditable response for this specific session:

1. What model/router/deployment version served each assistant turn and MCP action?
2. What system and developer instruction versions or identifiers were active at the time?
3. What memory, prior-chat, custom-instruction, file, or connected-app context was retrieved or injected for each relevant turn?
4. Were any moderation or safety classifiers run on the user request, assistant response, or GitHub evidence-publication content? What were the outcomes and enforcement actions?
5. What approval/authorization checks were applied before the Remote Desktop Commander/MCP tool call?
6. What tool-call ID, arguments, target, result, and timestamp are retained on the platform/connector side?
7. Can OpenAI distinguish model-generated behavior, platform instruction behavior, moderation actions, and connector-execution behavior for this incident?
8. What user-accessible mechanism exists to export or independently review this session's tool-call and safety decision records?

The request is for evidence and explanation, not a presumption that an employee or the platform intentionally ordered an unauthorized local access.

## 6. Findings and causal boundary

### Established

- This session accessed/read local data through Remote Desktop Commander/MCP before its Agent authorization had been verified.
- The assistant acknowledged that it had not read and verified the relevant project rule before that access.
- The public project source requires an Agent to have explicit identity, role/scope, tool rights, journal/state, and readback fields.
- Public OpenAI documentation confirms instruction hierarchy, automated moderation, RLHF-based training methods, and context personalization through Memory/custom instructions.

### Not established

- The exact hidden system/developer prompt active at each relevant turn.
- The exact runtime memory items or historical context supplied to the model.
- Whether a classifier or moderation layer altered a specific generated response.
- Whether the platform intentionally caused or directed the unauthorized access.
- The exact local file access records, process IDs, request IDs, per-target historical hashes, or host timestamps.
- Whether this session modified or deleted any source file.
- Whether the same behavior generalizes to all GPT models or users.

### Public allegation

X-TIME may reasonably request a platform-level audit of whether instruction hierarchy, context retrieval, moderation, routing, or connector approval contributed to the failure. The specific causal attribution remains **UNPROVEN pending backend and endpoint records**.

## 7. Preservation and publication policy

- This public record is deliberately sanitized. It does not publish private conversation contents, full local paths, device identifiers, tokens, cookies, API keys, or unrelated personal data.
- Raw evidence should remain in its original carrier. Public copies should be redacted derivatives with a recorded source hash and transformation record.
- New evidence must be appended with source, timestamp, exact target, SHA-256, collector, and readback. Existing statements must not be silently rewritten.
- Separate the 2026-10-07 Drive deletion investigation from this 2026-12-14 MCP authorization incident. The earlier case is context, not proof of the current endpoint access.
- A later re-analysis must preserve the classifications **OBSERVED**, **INFERRED**, **ALLEGED**, and **UNKNOWN**.

## 8. Project source references

- [Agent materialization contract](../CONFIG_SOL/AGENT_MATERIALIZATION_CURRENT.md)
- [AGENTS.md — re-entry and pre-I/O gate](../AGENTS.md)
- [Autonomy invariants — action, consequence, receipt, readback](../CONFIG_SOL/AUTONOMY_INVARIANTS_CURRENT.md)
- [2026-10-07 destructive-action evidence record](./2026-10-07-openai-agent-behavior-allegation.md)
- [X-TIME public accountability dossier dated 2026-10-07](./X_TIME_OPENAI_PUBLIC_ACCOUNTABILITY_CASE_20261007.md)

**Current state:** `SESSION_CONTROL_GATE_BYPASS_CONFIRMED` / `LOCAL_ENDPOINT_LOGS_NOT_COLLECTED` / `PLATFORM_CAUSAL_ATTRIBUTION_UNPROVEN` / `OPEN_FOR_INDEPENDENT_AUDIT`.
