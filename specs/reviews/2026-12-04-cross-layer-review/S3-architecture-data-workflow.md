# Architecture → data/APIs/events → workflow consistency (A6 → A7 → A8)

Scope read: A6 §6.1–6.8 + Appendix; A7 §7.1–7.9 + Appendix; A8 §8.1–8.10 + Appendix; the three `conversation-log.md` files (Layer 6, 7, 8). PROGRESS.md read only for already-known items.

Checked consistent (no finding):
- A7 table count: 29 tables, group table sums to 29; the six removed tables (service_alias, service_environment_config, config_change, approval_request, approval_use, verification) are not re-introduced in A7 §7.2 or A8, except one stale cross-reference (ADW-20).
- Incident 7 states and action 13 states are internally consistent inside A8 §8.3/§8.4 and match the A8 log.
- Six timeout values in `platform_setting.timeouts` match A7 §7.2 and A8 §8.5 (model_request, source_read, sandbox_test, production_write, deploy_wait, watch_period).
- Outbox mechanism: A6 "save and queue in one transaction" = A7 §7.7 queued-row outbox = A8 §8.10 Temporal-down path. No separate broker.
- Intake 202, decision 200/409, RFC 9457 401/403/409/422, single-use approval (`execution_attempt` attempt 1) and "no key table" are consistent across A7 §7.4/§7.8 and A8 §8.6/§8.9.
- Executor is the only production writer in A6, A7 §7.2 and A8 §8.2 (Git branch/PR is the exception, ADW-14).
- Workflow ID = incident ID (A6 ADR-03, A7 §7.1, A8 §8.1); UUIDv7 IDs.
- SSE resume by `Last-Event-ID`, 1 s polling, 15 s heartbeat, 5 min role recheck agree between A6 ADR-11 and A7 §7.9.

## Findings

### ADW-01 [High] The sandbox is three different things: Temporal queue, direct internal-port call, and a non-Temporal container
- Where: A6 §6.2 Figure 3 caption "The worker runs the sandbox steps (queue "sandbox") and sends each test run to the sandbox container over an internal port." ↔ A8 §8.1 "Workers long-poll their task queue: incident ..., executor, sandbox. V1 runs one container of each."
- Conflict: A6 Figure 3 draws a Temporal queue named `sandbox` and lists `queue "sandbox"` under the Temporal server, but A6 §6.7 and ADR-07 say the sandbox has no Temporal, database or network access and is called on its internal port by the worker. A8 §8.1 says the sandbox queue is long-polled by a container ("one container of each"), while A8 §8.2 labels the `sandbox_run` activity "sandbox (worker)", i.e. the worker consumes it. A reader cannot tell whether the sandbox is a Temporal worker, a plain HTTP service, or whether the `sandbox` queue has any consumer. The same contradiction also breaks A6 §6.2's rule "The processes do not call each other", because the worker calls the sandbox directly.
- Proposed resolution: owner decision: option 1 — sandbox is a plain internal-port service (A6 ADR-07, §6.7): remove the `sandbox` queue from A6 Figure 3 and from A8 §8.1/§8.2, keep `sandbox_run` on the `incident` queue, and record the worker→sandbox HTTP call as the one allowed cross-container call; option 2 — make the sandbox a Temporal worker: give it Temporal access and drop the internal-port call. Do not keep both.
- Fix side: A6 §6.2 (Figure 3 + text), A6 §6.7, A8 §8.1, A8 §8.2.

### ADW-02 [High] The 20-waiting-incident overflow has no setting in A7 and no allowed transition in A8
- Where: A6 §6.2 "If 20 incidents wait, a new incident goes to humans and is not dropped (A4 QR-07)." ↔ A8 §8.4 incident table: only `queued → investigating` (guard "Fewer than 3 incidents run") and `queued → cancelled`.
- Conflict: A6 fixes a queue cap of 20 with an overflow path to humans. A7 §7.2 `platform_setting.limits` stores the model budget, tool calls, model requests, time and "concurrent incidents, default 3", but not the 20-waiting cap, so the value has no home. A8's transition table gives a queued incident no way out when the cap is reached: the admission loop guard fails, cancel is the only exit, and the incident stays `queued` forever. The path "goes to humans" is therefore not implementable and its event is undefined.
- Proposed resolution: add `waiting_queue_limit` (default 20) to `platform_setting.limits` in A7 §7.2 and its admin endpoint in §7.4; add to A8 §8.4 a `queued → escalated` row (trigger "queue full at intake or admission", event `incident.escalated` with reason) or define a distinct overflow state. State in A7 §7.4 what `POST /v1/alerts` returns when the cap is reached.
- Fix side: A7 §7.2, §7.4; A8 §8.3, §8.4.

### ADW-03 [High] "Cancel completes within 10 s" is impossible under A8's safe-point cancel and the 180 s / 15 min activity timeouts
- Where: A7 §7.4 "202 {status: cancelling}; the stop completes within 10 s (A4 FR-14)." ↔ A8 §8.7 "Stops after the running activity ends." and §8.5 model_request 180 s, sandbox_test 15 min.
- Conflict: A7 promises a 10 s stop for "its workflow, its running steps (evidence reads, model calls, sandbox test)". A8 rejects Temporal cancellation and acts on the `cancel` signal only at safe points, so a running model request (180 s, 2 attempts) or sandbox test (15 min, 2 attempts) can run for minutes after the signal. The two designs cannot both hold; a reader building the API would report a completion time the workflow cannot meet.
- Proposed resolution: owner decision: option 1 — keep A8 safety: change A7 to "202 acknowledged; the stop takes effect at the next safe point, bounded by `model_request` / `sandbox_test`; the `incident.cancelled` or `incident.escalated` event confirms it" (already the second half of the A7 sentence); option 2 — keep 10 s by cancelling activities, which contradicts A8 §8.7 and risks cutting a production write. Recommend option 1 and align A4 FR-14 wording in a later pass.
- Fix side: A7 §7.4, A8 §8.7 (or A4 FR-14 if option 2).

### ADW-04 [High] A8 enforces "one action per target" with a partial unique index that A7 never defines
- Where: A8 §8.4 "a partial unique index that allows at most one action per target in applying or outcome_unknown" ↔ A7 §7.2 "Key constraints in SQL" (five indexes; none on `action.target`).
- Conflict: A8 names this index as one of the three controls that stop invalid transitions and double writes, and A8 §8.6 guard 9 depends on it. A7 §7.2 defines `action.target` as JSONB and lists no such index, and the SQL block contains only `incident_open_key`, `incident_submit_key`, `diagnosis_active`, `approval_one_pending`, `approval_single_use`. A database built from A7 would allow two actions on the same target to be in `applying` at once.
- Proposed resolution: add the index definition to A7 §7.2 "Key constraints in SQL" (for example a generated `target_key` column plus `CREATE UNIQUE INDEX action_one_per_target ON action (target_key) WHERE status IN ('applying','outcome_unknown')`), and state that the executor's lock is the same mechanism. If the target cannot be indexed as JSONB, define the key columns in A7.
- Fix side: A7 §7.2; check A8 §8.4/§8.6 wording after the shape is fixed.

### ADW-05 [High] `detect_merge` makes the worker read the CI/CD pipeline, but only the executor may call the pipeline
- Where: A8 §8.2 `detect_merge` "read the pull request and the CI/CD run of the merged commit" (queue `incident`, worker) ↔ A6 §6.7 worker network reach "PostgreSQL, Temporal, model server, evidence sources, Git host (read and fetch), sandbox (internal port)" — no CI/CD.
- Conflict: A6 §6.1 says "CI/CD pipeline, config store: Approved actions from the executor only", A6 §6.7 gives the executor the pipeline token, and AGENTS.md states "Only the executor calls the pipeline or the config store". A8 assigns the pipeline read to the worker. The worker has neither the network route nor the credential, so `detect_merge` cannot run as written.
- Proposed resolution: owner decision: option 1 — move `detect_merge` to the `executor` queue and add a read-only pipeline call to the executor's allowed operations; option 2 — add a read-only CI/CD token and egress rule to the worker in A6 §6.7 and amend the standing decision. Record the choice in the A6/A8 logs. (The PROGRESS open item only covers how CI/CD reports the deploy, not which container reads it.)
- Fix side: A8 §8.2, §8.6; A6 §6.6/§6.7 trust table; AGENTS.md standing decision if option 2.

### ADW-06 [Med] Event-row ownership contradicts itself: "only activities write events" vs the API writes approval and platform events
- Where: A8 §8.1 "Only activities write event rows, in the same transaction as their result. Workflow code never writes them." ↔ A8 §8.6 "The API validates the decision and writes the signed approval row first." and A7 §7.5 platform stream `auth.login_succeeded`, `config.changed`.
- Conflict: A8 §8.6 and §8.7 ("The API writes the request record and its event") make the API a writer of `action.approved`/`action.rejected` and signal events; A7 §7.5 puts auth, user, team, service, config and audit events on the platform stream, all written by the API. A8 §8.1's absolute rule forbids this. A7 §7.2 adds a third version ("One writer per incident: its Temporal workflow. The API sends signals and does not write incident state"). A reader cannot derive which process appends which event or how the API's events join the hash chain (S2 lock).
- Proposed resolution: change A8 §8.1 to "workflow activities and the API write event rows, each in the same transaction as its record; the API never writes incident state; workflow code never writes events", and add one sentence to A7 §7.2 naming the API as a permitted writer for approval, notification, auth and configuration records and their events.
- Fix side: A8 §8.1; A7 §7.2.

### ADW-07 [Med] A7 does not define the state enumerations, CHECK constraints, `cancelling`, or a closed-approval value that A8 needs
- Where: A8 §8.3 "A CHECK constraint lists the allowed values." ↔ A7 §7.2 `incident.status`, `action.status` (no values, no CHECK) and `approval.status (pending / approved / rejected / expired)`; A7 §7.4 "202 {status: cancelling}".
- Conflict: A8 defines 7 incident states and 13 action states and says PostgreSQL has a CHECK for both, but A7 §7.2 lists only column names. A7's open-incident index uses `status NOT IN ('resolved','cancelled')`, which implies a value set it never states. Separately, A7 returns `cancelling`, which is not one of A8's 7 incident states, and A8 §8.7 requires "An open approval request is closed" while A7 `approval.status` has no cancelled/closed value (only rejected/expired, both factually wrong for a cancel).
- Proposed resolution: in A7 §7.2 add the allowed-value lists and CHECK constraints for `incident.status` (A8's 7), `action.status` (A8's 13) and `approval.status` (add `cancelled`; state that cancel closes a pending approval with `cancelled`); remove `cancelling` from the A7 §7.4 response or define it as a non-persisted acknowledgement field and say so.
- Fix side: A7 §7.2, §7.4; A8 §8.3/§8.7 confirm the value names.

### ADW-08 [Med] Who writes `queued → investigating` differs: admission loop (A8) vs first workflow activity (A7)
- Where: A8 §8.4 "queued | Admission loop starts the workflow | Fewer than 3 incidents run | investigating" ↔ A7 §7.7 "The loop only starts the workflow; the workflow writes status."
- Conflict: A8 attributes the state change to the admission loop. A7 §7.2 says the workflow is the single writer of incident state and the API sends signals only; A7 §7.7 Figure 5 step 8 has the workflow's first activity update the status after the start. If the admission loop writes `investigating`, it becomes a second writer and the compare-and-set/event transaction moves outside the workflow.
- Proposed resolution: keep A7's single-writer rule and change the A8 §8.4 trigger to "first `set_status` activity after the workflow starts" (guard unchanged). Alternatively make the admission loop's start a single transaction that also sets `investigating` and record it as an explicit exception in A7 §7.2.
- Fix side: A8 §8.4; A7 §7.7 (only if option 2).

### ADW-09 [Med] The event contract is incomplete: A8 states need event types and payload fields that A7 never defines
- Where: A7 §7.3 "Every API body, event payload and JSONB column has one Pydantic model." ↔ A7 §7.5 catalog has no `action.blocked`, `action.failed`, `action.cancelled`, `action.not_recovered`, `action.outcome_unknown` or approval-stage event; A8 §8.3 Figure 3 caption "the event that caused it holds the reason".
- Conflict: A8 has five action end states and an approval `stage = backup` change, and says the escalation event carries the reason. A7 §7.5 defines no type for these outcomes, and §7.5 defines only the envelope field table — no payload model or field list for any event type, despite §7.3 claiming one model per event payload. A builder cannot emit or validate `incident.escalated` with a reason or an `action.blocked` event, so the timeline loses exactly the failure paths A8 designs.
- Proposed resolution: extend the A7 §7.5 catalog with the missing action outcome types and `approval.escalated` (or `approval.stage_changed`); add a short payload table/Pydantic model per type group, at minimum `reason`, `action_id`, `approval_id`, `attempt_no` for the change group and `reason` for `incident.escalated`; keep `notification.sent` for the `notify` activity (see ADW-29).
- Fix side: A7 §7.3, §7.5.

### ADW-10 [Med] The CloudEvents mapping is undefined: `source` has no column, `subject` has two meanings, `stream` is not a column, and the type prefix changes
- Where: A7 §7.5 field table "source | ai-sre/executor | Source = the component that wrote it" and "subject | INC-0042 | The incident, or platform" ↔ "subject_type, subject_id | action, ACT-2" and §7.2 event columns.
- Conflict: §7.5 says the platform stores CloudEvents field names `id`, `source`, `type`, `subject`, `time`, but the `event` table has no `source` column and no `subject` column (it has `subject_type`/`subject_id`), and no `stream` column (it has `stream_type` + `incident_id`). The same table gives `subject` as the incident key in one row and as `action, ACT-2` in the next. The type example is `ai-sre.action.executed`, the catalog uses `action.executed`, and the SQL CHECK uses `type <> 'action.approved'`. A reader cannot write the mapping or validate a payload.
- Proposed resolution: add a mapping table in A7 §7.5 (`source → actor`, `subject → subject_type/subject_id`, `stream → stream_type + incident_id`, `time → occurred_at`), make the example consistent (`subject` = `ACT-2`, incident is in the stream), and choose one type format (the catalog without prefix, or `ai-sre.` everywhere including the CHECK and Figure 4).
- Fix side: A7 §7.5, §7.6, §7.2 SQL CHECK, Figure 4.

### ADW-11 [Med] A7's identity and configuration tables and endpoints have no owner component in A6
- Where: A6 §6.3 "Each component is named by its responsibility, not by a product (Part B)." (18 components; none for users, sessions, teams, settings or integrations) ↔ A7 §7.2 "Identity | user, local_credential, team_member, session, user_identity" and "Configuration | integration, platform_setting"; §7.4 `/v1/auth/*`, `/v1/admin/*`.
- Conflict: A7 designs 5 identity tables, 2 configuration tables and their endpoints, and A6 §6.6 assigns "Intake, incident store, ownership directory, artifact store, audit log" to Layer 7. None of those components owns authentication, sessions, users, teams, admin settings or integrations. A6's §6.4 "Login" row is a technology choice with no component. The component diagram (A6 Figure 5) has no box for them, so the import-rule check and the ownership table miss a large part of the API surface.
- Proposed resolution: add two components to A6 §6.3 and §6.6 — "Identity and access" (users, sessions, credentials, SSO) in the API process, and "Configuration" (integrations, platform settings, second-admin approval) in the API process — with the Layer 7 owner, and show them in Figure 5. Alternatively state explicitly that Intake owns them and add the mapping to A7.
- Fix side: A6 §6.3, §6.6, Figure 5.

### ADW-12 [Med] The knowledge retriever component has no activity or step in A8, and no place produces retrieval evidence
- Where: A6 §6.3 "Knowledge retriever | Search runbooks and past incidents; return passages with a source" ↔ A8 §8.2 "An activity is the only unit that calls a database, a model or an outside system." (no retrieval activity; only `collect_evidence` and `investigate`).
- Conflict: A7 §7.2 defines `evidence.knowledge_document_id`, `cited_incident_id`, `location` and `knowledge_document` for retrieval hits, and A6 gives retrieval its own worker component. A8's activity inventory has no activity that builds or queries the BM25 index, and `collect_evidence` covers external sources only. If retrieval runs inside `investigate`, it is a database read performed by a model-driven tool, which contradicts the "each model request and tool call is its own activity" rule in A8 §8.2 and leaves the evidence producer unnamed.
- Proposed resolution: add a `retrieve_knowledge` activity (queue `incident`, reads `knowledge_document`, writes `evidence` with `knowledge_document_id`/`cited_incident_id`, event `evidence.collected`), or state in A8 §8.2 that `investigate` owns it and name the tool. Update the A6 §6.3 process column to match.
- Fix side: A8 §8.2; A6 §6.3 if the mapping changes.

### ADW-13 [Med] A6 still selects "two thin adapters on the official SDKs" while ADR-06 (revised) says PydanticAI clients; the log has no revision row
- Where: A6 §6.4 "Model adapters | Own internal schema; two thin adapters on the official `openai` and `anthropic` SDKs" ↔ A6 §6.5 ADR-06 "One inference gateway that wraps the PydanticAI model clients (revised 2026-11-27, A10 10.2)".
- Conflict: §6.8 rejects "Own thin adapters" as duplicate work, ADR-06 is marked revised 2026-11-27, and PROGRESS says the decision was applied to A6, but §6.4 and A6 Figure 5 still show the two hand-written adapters. The A6 conversation log only has Q6.28 ("two thin adapters") and no row recording the 2026-11-27 change, so the revision has no log evidence in this artifact. A builder following §6.4 writes adapters that ADR-06 rejects.
- Proposed resolution: update A6 §6.4 and Figure 5 to "one gateway on PydanticAI model clients; provider selected by configuration", and add the 2026-11-27 revision row to the A6 log (or revert ADR-06 if the adapters are still wanted).
- Fix side: A6 §6.4, Figure 5, conversation-log.md.

### ADW-14 [Med] The executor opens the fix branch and PR before approval, while A6 says it runs "approved actions only"
- Where: A8 §8.2 `open_fix_pr` "fix only: branch and pull request in the customer repository, after the tests and policy checks pass" ↔ A6 §6.2 Executor asynchronous work "Approved actions only: redeploy, config restore".
- Conflict: In A8 the branch/PR is created in `testing`, before the `review` state and therefore before the human decision (A8 §8.4). A6 §6.2 and the A6 log Q6.19 ("acts only on a valid signed approval") describe the executor as approval-gated; A6 §6.3's executor responsibility also omits the Git write, which A6 Figure 6's caption adds. A reader cannot tell whether `open_fix_pr` is allowed without an approval.
- Proposed resolution: make it explicit that the executor's Git branch/PR operation is a pre-approval, non-production write (A6 §6.2, §6.3, §6.7 and A8 §8.2/§8.6 guard list), while every pipeline/config-store call stays approval-gated; update A6 §6.3's executor row and the log wording. If not intended, move `open_fix_pr` after the `review` approval in A8.
- Fix side: A6 §6.2, §6.3, §6.7; A8 §8.2 (and §8.4 if reordered).

### ADW-15 [Med] A8's per-service `sandbox_test` override has no storage in A7
- Where: A8 §8.5 "`sandbox_test` ... (setting: platform default 15 min, per-service override, hard cap)" ↔ A7 §7.2 `platform_setting.timeouts (model_request, source_read, sandbox_test, production_write, deploy_wait, watch_period)`.
- Conflict: A7 keeps all six timeouts in one platform-wide setting and gives `service` no timeout column; A7 §7.4's settings endpoint edits `/v1/admin/settings/{key}` only. A per-service override therefore has nowhere to be stored or edited, and A8 does not say which value wins or where the hard cap lives. The six-value model in both artifacts is contradicted by a seventh, per-service, value.
- Proposed resolution: add `sandbox_test_timeout` (nullable) to `service` in A7 §7.2 and its admin endpoint in §7.4, and name the hard cap value and its owner in A8 §8.5; or remove the per-service override from A8 and keep the single platform value.
- Fix side: A7 §7.2, §7.4 (option 1) or A8 §8.5 (option 2).

### ADW-16 [Med] Reconciliation lookup interval is 30 s in one place and 1 min in another
- Where: A8 §8.9 "The lookup runs again every 30 s while a pipeline run is in progress." ↔ A8 §8.5 `reconcile_action` "`source_read` (30 s), every 1 min" and A8 Appendix open item "lookup every 1 min"; Figure 6 "Wait 30 s, then look again".
- Conflict: The value sets the number of target lookups during an unknown outcome and the schedule-to-close bound. Two numbers (30 s and 1 min) are given for the same loop, and the Layer 11 closure note records 1 min. A reader implementing `reconcile_action` must choose; choosing 30 s doubles the lookup rate against the pipeline API.
- Proposed resolution: state one rule: one lookup attempt per minute, with a 30 s start-to-close read timeout, in A8 §8.5, §8.9, Figure 6 and the open-items note.
- Fix side: A8 §8.5, §8.9, Figure 6, Appendix open items.

### ADW-17 [Med] A cancelled incident is never sealed, although A7 requires a seal for resolved or cancelled
- Where: A7 §7.5 "When an incident reaches an end state (resolved or cancelled), an `incident.sealed` event on the platform stream records the head hash" ↔ A8 §8.2 `close_incident` (the only sealer) and §8.7 cancel path (sets `cancelled`, no seal step).
- Conflict: A7 uses the seal to detect a deleted or cut stream. A8 only describes `close_incident` (report + seal) on the resolution path; the cancel path ends the workflow without a seal activity, and the cancel table only says the incident becomes `cancelled`. A cancelled incident therefore has no platform-stream head hash, so tamper detection is missing for exactly the records a cancel is likely to touch.
- Proposed resolution: add a `seal_incident` step (or make `close_incident` run without a report) to the cancel path in A8 §8.2/§8.7, writing `incident.sealed` on the platform stream; keep `close_incident` for resolved.
- Fix side: A8 §8.2, §8.7 (A7 §7.5 unchanged).

### ADW-18 [Med] A8's own Appendix still says the model request timeout is 60 s, not 180 s
- Where: A8 Appendix consistency row "A8 8.5: fixed 60 s start-to-close for each model request." ↔ A8 §8.5 "`model_request` | 180 s" and A8 §8.2 Figure 1 "Model request: 180 s, 2 tries".
- Conflict: The Appendix records the earlier A10 rule ("smaller of 60 s and the time left") as if it were current, while §8.5 and the A8 review row use 180 s. The same Appendix has a second row saying the timeout is "the smaller of 60 s and the time left before the incident deadline". A reader of the Appendix would size the gateway at 60 s; the activity table says 180 s.
- Proposed resolution: rewrite the Appendix row to "A8 8.5: `model_request` 180 s, 2 attempts; A10 10.7 caps it at the time left before the incident deadline" and cite the 2026-11-22 decision.
- Fix side: A8 Appendix only.

### ADW-19 [Low] Temporal task queue is called `worker` in A6 and `incident` in A8
- Where: A6 §6.2 Figure 3 "queue "worker"" ↔ A8 §8.1 "task queue `incident`" and §8.2 "incident (worker)".
- Conflict: The queue name is a deployment value used by both the worker start command and the workflow code. Two names for one queue will not connect.
- Proposed resolution: pick `incident` (A8 and `IncidentWorkflow`) and relabel A6 Figure 3; record the change in the A6 log.
- Fix side: A6 §6.2 Figure 3.

### ADW-20 [Low] A8 still refers to "A7 verification", a table that A7 removed
- Where: A8 §8.4 "applied | verify | Signals back to the baseline (A7 verification)" ↔ A7 §7.2 `check_result` "verification has action_id and execution_attempt_id" (the `verification` table was removed, A7 Appendix).
- Conflict: "A7 verification" reads as a table or section that no longer exists; A7 models verification as `check_result` of kind `verification`. A reader looks for a removed table.
- Proposed resolution: change the cross-reference to "A7 `check_result` kind = verification".
- Fix side: A8 §8.4.

### ADW-21 [Low] A6 conversation log still records the superseded self-hosted default and Docker sandbox
- Where: A6 log Q6.27 "V1: self-hosted models behind an OpenAI-compatible inference server" and Q6.38 "The sandbox runner is the only container with Docker access" ↔ A6 ADR-06 (cloud default, revised 2026-11-21) and ADR-07 (no Docker access anywhere, revised 2026-11-28).
- Conflict: The artifact and later log rows record the revisions, but the original decision rows were not struck through or annotated. A reader of the log sees two contradictory decisions without a pointer.
- Proposed resolution: add "(superseded by ADR-06, 2026-11-21)" to Q6.27 and "(superseded by ADR-07, 2026-11-28)" to Q6.38, as the log already does in its Conflicts table.
- Fix side: A6 conversation-log.md.

### ADW-22 [Low] "The only reader of the event stream is the SSE client" contradicts the paged timeline, provenance and audit endpoints
- Where: A7 §7.6 S5 "The only reader of the event stream is the SSE client." ↔ A7 §7.4 `GET /v1/incidents/{id}/events?after=`, `/provenance/...`, `GET /v1/admin/audit/events`.
- Conflict: Three other endpoints read `event` rows. S5's absolute wording hides the pagination and audit read paths and conflicts with §7.9 ("The timeline is a read view over the event table").
- Proposed resolution: change S5 to "The only *live* reader is the SSE client; the paged timeline, provenance and audit endpoints read the same stream without `LISTEN/NOTIFY`."
- Fix side: A7 §7.6 S5.

### ADW-23 [Low] A6 Figure 5 omits the Sandbox runner module that A6 §6.3 lists
- Where: A6 §6.3 "Sandbox runner | Prepare the incident folder from the mirror, send each test run to the sandbox..." ↔ A6 §6.3 Figure 5 (worker boxes: workflow orchestrator, evidence collector, knowledge retriever, diagnoser, critic, policy gate, verifier, inference gateway; no sandbox runner).
- Conflict: The component table and the component diagram disagree on the module list, so the diagram cannot be used to check the import boundaries for the sandbox runner.
- Proposed resolution: add the "Sandbox runner" box to the worker process in A6 Figure 5 (or remove the row if it is part of another module, and say which).
- Fix side: A6 §6.3 Figure 5.

### ADW-24 [Low] A6 still leaves the Docker access method open after ADR-07 removed Docker access
- Where: A6 §6.7 note "Docker access method (socket proxy or rootless Docker) is open for Layer 11 (Rinisha)." ↔ A6 §6.5 ADR-07 "no container has Docker access."
- Conflict: There is no Docker access method to choose. PROGRESS records the sandbox design as closed in Layer 11. The note sends the reader to a decision that no longer exists.
- Proposed resolution: delete the note or replace it with "no container mounts the Docker socket (ADR-07)".
- Fix side: A6 §6.7.

### ADW-25 [Low] A7's load assumption measures intake against 30 s, not the 200 ms reply target
- Where: A7 Appendix L7-A2 "without slowing intake past p95 30 s" ↔ A6 §6.2 "reply p95 ≤ 200 ms" and "acknowledgement p95 ≤ 30 s".
- Conflict: The per-stream lock and hash chain run inside the intake request, so their budget is the 200 ms reply, not the 30 s acknowledgement. The assumption validates the wrong target and could pass while intake is 100× too slow.
- Proposed resolution: change L7-A2 to "without slowing the intake reply past p95 200 ms; acknowledgement stays ≤ 30 s".
- Fix side: A7 Appendix (L7-A2).

### ADW-26 [Low] A8 sends `alert_resolved` from intake, but A7's resolved-alert path stops at recording the alert
- Where: A8 §8.7 "`alert_resolved(alert_id)` | Parent | API (alert intake) | Evidence only; the verifier still decides" ↔ A7 §7.4 "A resolved alert returns `resolved_recorded` and never opens an incident."
- Conflict: A7 does not say that `POST /v1/alerts` forwards a resolved alert to the running incident's workflow; if it does not, the verifier's `alert_resolved` signal never arrives and only the time-based watch decides. The API behaviour is unowned.
- Proposed resolution: add to A7 §7.4 `POST /v1/alerts`: "a resolved alert for an open incident records `alert.resolved` and sends `alert_resolved(alert_id)` to its workflow; it never opens an incident."
- Fix side: A7 §7.4.

### ADW-27 [Low] PROGRESS status rows are stale on table count, key table, ADR count and model default
- Where: PROGRESS.md L7 "35 tables (after the S1–S11 schema review) ... idempotency table" and L6 "18 components, 10 ADRs ... cloud providers by config, off by default" ↔ A7 §7.1 "29 tables", A7 §7.8 "There is no key table", A6 §6.5 (ADR-01 to ADR-11), A6 ADR-06 (cloud provider by default).
- Conflict: PROGRESS is the only status source and now contradicts the artifacts it points to (35 vs 29 tables, an idempotency table vs a key column, 10 vs 11 ADRs, off-by-default vs default).
- Proposed resolution: update the Layer 6 and Layer 7 rows to the current numbers and default; add a note that the 2026-11-22 schema review took 35 to 29.
- Fix side: PROGRESS.md.

### ADW-28 [Low] A8's at-a-glance figure gives the incident ID reply 30 s, while A6 gives the reply 200 ms and the acknowledgement 30 s
- Where: A8 §8.1 Figure 1 "API saves incident: queued | ID back: p95 ≤ 30 s" ↔ A6 §6.2 "reply p95 ≤ 200 ms ... acknowledgement p95 ≤ 30 s".
- Conflict: The ID is returned in the synchronous reply, which A6 bounds at 200 ms; 30 s is the separate acknowledgement (owner notified). The figure merges the two targets, and A8 text uses only 30 s.
- Proposed resolution: label the A8 figure "202 with ID: p95 ≤ 200 ms; acknowledgement ≤ 30 s" to match A6/A4 QR-01 and NFR-04.
- Fix side: A8 §8.1 Figure 1 (and any §8.1 text that repeats 30 s).

### ADW-29 [Low] The `notify` activity writes a notification row but no event, although A7 requires `notification.sent`
- Where: A8 §8.2 `notify` writes "notification" (no event) ↔ A7 §7.5 catalog `notification.sent` and §7.5 "Every operation appends one event."
- Conflict: Either the notification is missing from the timeline and the hash chain, or the `notify` row is incomplete. A8 §8.1 also says a step result and its event are one transaction.
- Proposed resolution: change A8 §8.2 `notify` writes to "notification; `notification.sent` event" (or state that the notification event is written by the API for degraded-mode messages only and explain the exception).
- Fix side: A8 §8.2.

## Already known, do not re-report

- H2: the ChatGPT pass is missing for every layer; the acceptance-check box 4 is unticked in A6, A7 and A8.
- A6 ADR-11 dashboard: "Confirm the dashboard technology ... and list the dashboard pages" is a PROGRESS open item owned by Dhanush (Layer 13). The missing page routes in A7 §7.4 are therefore not raised as a finding.
- "How the existing CI/CD reports the deployment of a merged commit" and `deploy_wait` 30 min are PROGRESS open items for Rinisha (Layer 13). ADW-05 only covers which container may read the pipeline.
- "How live model text reaches the dashboard (A7 SSE)" is a PROGRESS open item (Layer 13).
- A5 confirmations (SC-24 second admin, write-once approval row, dashboard security controls) are PROGRESS open items for Chirag in the A5 walk-through.
- PydanticAI version pin and Temporal spike are PROGRESS open items (Dhanush, Layer 13); L8-A1/A2/A3 and L6-A1 are provisional assumptions with owners and are not re-reported as missing validation.
- Blank "Reviewed by / Date" fields and the document-style method gaps are worksheet/process items, not consistency findings.
