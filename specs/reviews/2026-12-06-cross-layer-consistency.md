# Cross-layer consistency check of A1 to A11 (2026-12-06)

Method: 15 Haiku subagents, one narrow topic each, read-only. The orchestrator then checked the items in section 1 against the artifact text. No artifact was changed.

## 1. Checked against the text

### Owner decision needed

| # | Conflict | Where |
|---|---|---|
| 1 | AGENTS.md, A2 and A5 SC-24 give one default cloud provider. A6 ADR-06 and A10 turn on two (Anthropic main, OpenAI reviewer). The A10 decision is logged; AGENTS.md was not changed. | AGENTS, A2, A5, A6, A10 |
| 2 | "Stopped within 10 s" (A4 FR-14, A7) against "Stops after the running activity ends" (A8 8.7). A model request can take 180 s. | A4, A7, A8 |

### Would make a builder build the wrong thing

| # | Conflict | Where |
|---|---|---|
| 3 | A9 stops on critic `escalate` or `no_verdict`. A8 only records the critic review ("not a vote") and has no such transition. A8 has no critic step for a fix, but A9 requires one. | A8 8.2, 8.4; A9 9.1, 9.2 |
| 4 | Evidence rule: at least 1 supporting item (A8) against at least 2 from 2 sources (A9). | A8 8.4; A9 9.7 |
| 5 | Queue limit of 20 with overflow to humans (A4, A6) has no setting in A7 and no transition in A8. | A4 QR-07, A6, A7, A8 |
| 6 | Time and budget limits escalate (A4, A9, A10), but A8 has no transition for them. | A8 8.4 |
| 7 | A8 8.4 keeps the incident state when a fix is rejected or expires while recovery is open (A11 agrees). A8 8.6 says expiry and reject make the incident escalated, with no exception for a fix. | A8, A11 |
| 8 | A model integration can be edited by one admin (`PATCH /v1/admin/integrations`, including its endpoint). The second-admin rule covers only the `models` setting. This bypasses A5 SC-24. | A5, A7 |
| 9 | Queue names: `worker` (A6 figure) against `incident` (A6, A8). A11 lists the worker queues as `worker, sandbox`. | A6, A8, A11 |
| 10 | A2 still has one Docker sandbox built per incident. A6 and A11 have one static sandbox container. | A2; A6, A11 |
| 11 | A5 ST-18 still expects a password re-entry to approve. A7 `Decision` schema still has `password`. Re-entry was removed (A5 RR-6). | A5, A7 |
| 12 | A1 still undoes an applied fix when errors return. A8 and A11 keep the merged fix (2026-12-05). | A1; A8, A11 |
| 13 | A4 NFR-12 needs a circuit breaker. A5 to A11 never design one. | A4 |
| 14 | A4 NFR-07: a new SEV1 takes the slot of a fix-phase job. A8 states pre-emption but only orders the queue; nothing pauses a running job. | A4, A8 |
| 15 | A5 SC-02 (5-minute replay window) and SC-10 (random boundary markers) do not appear in A7, A9 or A10. | A5, A7, A9, A10 |
| 16 | The fix branch is `<prefix>/<incident id>` and an existing branch or PR is reused. A revert PR in the same incident would reuse the merged one (inferred). | A11 |

### Smaller

| # | Conflict | Where |
|---|---|---|
| 17 | `patch_hash`: A11 puts it on the patch row. A7 has it only in the sandbox check details. | A7, A11 |
| 18 | A6 still names "two thin adapters" on vendor SDKs; the same artifact later says PydanticAI clients. A6 still lists the Docker access method as open. | A6 |
| 19 | The A9 example uses `PAYMENT_TIMEOUT`; incident A is `REQUEST_TIMEOUT_SECONDS`. | A3, A9 |

## 2. Reported by subagents, not checked by the orchestrator

Check each item before you change an artifact.

- Reviewer-differs-from-main: the investigator is not in the A7 check, and no startup refusal exists (A5 SC-24).
- A9 cites A4 NFR-06 for the 30-request cap; A4 does not contain it.
- A2 2.3 still says the agent can use write tools; A9 gives agents read tools only.
- A7 has no values for action states; no event types for blocked, failed or outcome_unknown.
- One approval `expires_at` column serves two validity periods.
- Sandbox per-test timeout, hard cap and token caps have no setting key in A7.
- A6 or A11 network lists omit the package index that the worker uses to build environments.
- "Executor" names both the production writer and the sandbox service.
- A1 self-recovered incident (open item E7, owner Layer 8) has no A8 state.
- PROGRESS.md layer rows 6 and 7 have old counts (10 ADRs, 35 tables, sandbox runner process).
- "F1" to "F9" labels cited from A7 are defined only in the Layer 7 log; A1 uses "F1" for a different item.
- A9 still lists the fix approval record (F7) as open; it was closed on 2026-11-28.
- Whole-incident 60 min cap: no clock, and no rule for human waits in A8 or A10.

## 3. The 2026-12-04 review was not applied

[S3](2026-12-04-cross-layer-review/S3-architecture-data-workflow.md): the re-check reports all 29 findings still open.
[S4](2026-12-04-cross-layer-review/S4-workflow-agents.md): of 21 findings, 20 reported still open and 1 partly fixed.
These overlap items 2 to 6 and 9 above.

## 4. Rejected claims

- "The incident folder is not deleted at close": A11 deletes it.
- "A8 allows 3 production writes, A11 allows 2": an A8 rerun goes to reconciliation, not to a new write. The wording can be clearer.
- "A8 blocks the author from approving a recovery": rule M11 itself permits it. The wording can be clearer.

## 5. Mostly consistent

The 2026-12-05 code-fix decisions are carried through, except item 12. Budget values, approval validity times, revision counts, V1 scope and cited control IDs matched in the subagent checks.

## 6. Fixes applied (2026-12-06, same day)

Decisions by Dhanush: D1 two providers; D2 no second admin for a model-provider change; D3 stop within 10 s without waiting (applying write exempt).
All items in section 1, the S3/S4 findings and the drifts in section 2 were applied by one fixer per artifact, then re-checked by 4 regression checkers; their findings were fixed.

Owner decisions applied in a second pass (approved by Dhanush, same day):
- Circuit breaker dropped (A4 NFR-12; A3 mention removed).
- Revert PR branch is `<prefix>/<incident id>-revert` (A8, A11).
- Self-recovered incident: `resolved` with reason `self_recovered` (A1 E7 closed; A7, A8).
- Incident B uses `orders` instead of `payments` (A3, A5, A10).
- Code run 60 s, sandbox hard cap 120 s (provisional; A2, A4, A5, A7 to A11). A7 `limits` keys: `code_run_timeout_seconds`, `sandbox_hard_cap_seconds`, `max_input_tokens`, `max_output_tokens`, `max_input_tokens_per_request`, `max_fix_revisions`.
- Second admin for login mode and SSO: kept.
- Writer choices accepted (pause_fix/resume_fix, final-state workflows, critic escalate -> blocked, target_key, knowledge ingest, incident.diagnosed, 2 s/5 s heartbeat). A10: alert-block marker random once per incident.
- Small leftovers fixed: A9 `diagnosis.feedback_*`, A8 `load_rules_and_map` and `retrieve_knowledge` mapping, A11 ledger names, A2 Figure 1 count (13 of 16).
- Whole-incident limit is 90 min with human waits not counted (A2, A4, A8, A9, A10). An earlier "60 min" in this process was a slip.

Accepted by Dhanush (no change): resolves by a human or by verified recovery carry no reason code; per-role output caps per request have no values.

Figure and print check (same day): every figure in A1 to A11 was rendered and checked for text outside its box and overlapping text. Fixed: A10 Figure 1 (overlapping lines), A8 Figure 1 (text past its box), A8 Figure 3 caption, A11 Figure 5 (last line cut off), A3 Figure 3 (two "orders" boxes), A1 Figure 6 (self-recovery arrow now ends at Recovered), A4 Figure 4 (label cut off at the right edge), A6 Figure 3 (a line crossed the Docker host title). A2 2.4 and Figure 1 now state the 90 min whole-incident limit. The reader PDF builds (100 pages). Remaining checker flags are false positives (labels on lines, matrix axis labels).
