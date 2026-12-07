# Final end-to-end verification of A1 to A13 (2026-12-06)

Method: Claude as orchestrator; all audits and edits by Haiku subagents.
- Audit: 13 per-layer auditors (correctness, internal and text-vs-figure contradictions, template, SVG validity) and 7 cross-cutting auditors (X1 numbers and limits, X2 states/reasons/events, X3 schema/API/settings, X4 architecture, X5 security/approval/models, X6 rendered diagram layout, X7 propagation of Layer 11–13 decisions). About 375 findings.
- Triage by Claude: High findings checked against the text; false positives dropped; decision-class findings ruled where one answer follows from a logged decision; five trade-offs held for the owner.
- Fix: 13 fixers (one per artifact), then 1 enum reconciler (A7 against A8), 4 regression checkers (diff against a pre-fix snapshot, rendered figures, held topics, sign-off cells), and 4 sweep fixers.
- Final checks by Claude: all SVGs parse; renderer shows no text overflow or overlap; Reviewed by / Date / Team / Room cells are as before (fills by fixers in A1, A5 and A7 were reverted); held topics unchanged.

## Dropped as false positives
- L04-02: A8 "Cancel waits for a safe point" is the old value in a change-log row.
- L12-1: the logged design keeps state `not_recovered` with reason `verification_inconclusive` (wording aligned only).
- SVG "parse errors" on `&middot;`, `&ge;`, `&le;`: valid in HTML inline SVG.

## Major changes applied (behaviour; one answer followed from a logged decision)

| # | Change | Artifacts | Basis |
|---|---|---|---|
| 1 | A1 fix step: the human merges the fix and the pipeline deploys it (was "the platform applies the fix"). | A1, A2 | AGENTS standing decision, A8, A11 |
| 2 | A1 recovery proof = the alert's own condition clear for the whole watch window; the pre-incident level is shown to the human only. | A1 | A4 FR-13, A11 |
| 3 | A fix that ends rejected, expired, failed or blocked while recovery is open changes no incident state. | A1, A2 | A8 §8.4, A11 §11.13 |
| 4 | Cancel or take-over while an action is `applied` (verification open) escalates the incident; it is never `cancelled`. | A8 | A8 §8.7 |
| 5 | A fix critic `escalate` / `no_verdict` blocks the fix action only; the A9 stop rows apply to diagnosis. | A8, A9 | Parallel recovery and fix (2026-12-05) |
| 6 | Already-fixed bug: fix action `blocked`, reason `already_fixed`, no revision, no PR. | A7, A8, A9 | A9 §9.9, A11 §11.5 |
| 7 | A recovery action that ends `blocked` escalates the incident (reason `check_failed`). | A8 | No other exit existed |
| 8 | Pre-emption (`pause_fix` / `resume_fix`) adds no state: the fix action keeps its state, the incident stays `remediating`. §8.4 rows added. | A6, A8 | A4 NFR-07, A8 §8.1 |
| 9 | `outcome_unknown` after reconciliation runs out: incident escalated, target locked until an operator records the outcome (`record_outcome`, `POST /v1/actions/{id}/outcome`, audited). | A7, A8 | A8 had no exit |
| 10 | Take-over while `queued` escalates (reason `take_over`) with no workflow work started. | A8 | Missing transition |
| 11 | Verify activity timeout = 2 windows + 1 min (window = max(watch_period, 2 × alert `for`)), 1 attempt; the one watch extension fits inside. | A8 | A11 §11.12 |
| 12 | Reconciliation is time-limited only (every 1 min until deploy_wait + 2 min); "max 2 attempts" removed. | A11, A12 | A8 L8-A2 |
| 13 | Fix revisions reuse the one incident branch and PR; a new revision is a new commit; the approval binds to action_hash and head_sha. | A8, A11 | Branch name `<prefix>/<incident id>` |
| 14 | The executor, not the agent, opens the fix branch and PR (A5 access table and SC-07). | A5 | A8, A11 |
| 15 | Redeploy and config restore use the emergency path (no new staging or QA); a fix uses the normal path. | A8, A11 | AGENTS standing decision, A2 |
| 16 | Token reservation uses the cache-write rate when caching is on, so a request never costs more than its reservation. | A10 | Provider cache pricing |
| 17 | Quota or spend-cap errors are non-retryable and escalate; 429 keeps one retry with Retry-After; other retries use the A8 backoff. | A10, A12 | Retry cannot help a quota stop |
| 18 | Closed escalation-reason enum in A7 (25 codes); every A8 escalation row names its code; `must_escalate` and `escalation_reason` on the diagnosis. | A7, A8, A9 | One vocabulary |
| 19 | Cancel and take-over by the submitter or the approver; backup approver = on-call backup level. | A1, A4, A5, A11 | A7, A11 |
| 20 | A12 worst recovery path corrected to 52 + 2W min (was "62 min"); it fits the 90 min limit while W ≤ 19 min. | A12 | Arithmetic |
| 21 | Full evaluation dataset runs by hand before release and before merging a prompt, model or workflow change (was "on every change"); A13 keeps `make eval` manual. | A12, A13 | A13 is the later decision |
| 22 | A13: NFR-06 acceptance moves to M2; the M5 relative blocker compares with the baseline recorded at the end of M2; backup restore drill deferred after V1 (A4 NFR-09). | A4, A13 | Build order; A12 §12.6 |
| 23 | Readiness = PostgreSQL reachable and migrations at head (no Temporal check). | A7, A12 | A12 |
| 24 | Fallback owner team: `team.is_platform_team` only (`fallback_team_id` key removed); `webhook_basic` auth removed (A5 SC-02). | A7 | One source; threat model |
| 25 | A6: Investigator and Fixer agents and the coordinator's three code functions added; secret store in the trusted zone; an ADR revision keeps its ID with a dated line. | A6 | A9, A5 |
| 26 | A9: code mode is a developer experiment switch, off by default; typed tools are the V1 default. | A9 | A13 |

## Decisions needed (held, not applied)
D1 stop during a PostgreSQL outage; D2 held-out (n=6) release gate; D3 SSO in V1; D4 how CI e2e resets the testbed; D5 where the `orders` service lives.

Owner answers (Dhanush, 2026-12-07), applied with Appendix and log rows:
- D1: cancel and take-over return 503 with `Retry-After` during a PostgreSQL outage; the 10 s stop applies while PostgreSQL is up (A4 FR-14 and Figure 2, A8 8.10, A12 12.5, AGENTS.md).
- D3: SSO (OIDC, CLI device-code flow) is built in M1 as A13 T1.8; A5, A6 and A7 unchanged.
- D4: CI `e2e` resets only the local Git test double; the developer runs `make testbed-reset` on GitHub by hand (A13).
- D5: `orders` lives in `shop-api-testbed` with its own `testbed-ctl` pipeline (A13 T2.6); L2-A1 exception for the testbed only (A2, A3).
- D2: the release gate uses the dev split against the baseline; the 6 held-out cases are reported with n, not gated (A12 12.8, Figure 9, gate table, release rule). Matches A13 13.8.

## Smaller open items
Alert dedupe key when `external_alert_id` is null (L07-16); alert grouping window and per-source timeouts (L07-10); `resolve` signal field name (`resolution`) vs A7 body field (`reason`); A12 Figure / A8 §8.10 resend wording (R4-08, R4-09); A8 Figure 4 arrows review→blocked and blocked→proposed stated in the caption, not drawn; A7 has no separate at-a-glance figure (exception recorded). Print preview in Chrome was not run for the changed figures; the headless renderer check is clean.

Closed on 2026-12-07: A6 ADR-10 adds Langfuse; A7 drops `grouping_window` (grouping by the open-incident key, no time window), applies `source_read` 30 s to each source, and adds a unique index for alerts with no `external_alert_id`; A8 `resolve(reason, user_id)`; A1 follows A5 SC-04 on self-approval and A11 §11.6 on an unanswered fix request. R4-08 and R4-09 were already fixed.

Working files (findings, rulings, fix reports, regression reports) were kept in the session scratchpad and are not part of the repository.
