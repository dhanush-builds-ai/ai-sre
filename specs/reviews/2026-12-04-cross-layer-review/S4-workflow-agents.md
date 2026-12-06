# Workflow (A8) ↔ agent design (A9)

Scope read: `specs/layer-08-workflows-state-machines/artifact-8-workflow-specification.html` (8.1–8.10, Figures 1–6, Appendix), `specs/layer-08-workflows-state-machines/conversation-log.md` (Q8.1–Q8.48, review rows 2026-11-21 to 2026-11-22, conflicts table), `specs/layer-09-agent-architecture/artifact-9-agent-design-specification.html` (9.1–9.11, Figures 1–9, Appendix), `specs/layer-09-agent-architecture/conversation-log.md` (Q9.1–Q9.53, review rows 2026-11-21 to 2026-12-01, assumptions, conflicts), plus AGENTS.md standing decisions and PROGRESS.md open items.

Checked consistent (no finding):
- One retry owner: A8 8.5 "only the Temporal activity retry policy retries", SDK `max_retries=0`, gateway sends once ↔ A9 9.1/log Q9.7 (rule restated, not changed); A9 Figure 3 "180 s (setting), 1 retry" matches A8 8.5.
- Hub and spoke: A9 9.1/9.2 "Agents never call each other"; evidence requests from diagnoser and critic go through the coordinator to the investigator. No A8 step has an agent-to-agent call. (One stale appendix row, WA-12.)
- Approval: A8 8.6 (signal `decision(approval_id)`, backup approver 10/15 min, 24 h expiry, guards) ↔ A9 9.1/9.2 "a human approves every production write". No conflicting value.
- Baseline evidence by code: A8 Figure 2 "Baseline evidence — code, tool layer" ↔ A9 9.2 "Baseline context — code, no model".
- Recovery map: two V1 actions (redeploy last known-good artifact, restore previous config version) in A8 8.1 and A9 9.2; "recovery before fix" in both.
- Diagnosis `result` = `cause_found` / `inconclusive` in A8 8.4 and A9 9.7.
- Evidence rule location: A8 8.4 says "Exact rule: the A9 9.7 evidence rule" and Appendix records A9 as the owner. (Threshold text differs, WA-04.)
- Revision counts: 1 diagnosis revision (A8 Figure 2 "≤ 1 revision", A9 9.9) and 3 fix revisions / 4 fixer outputs (A8 8.4, A9 9.9).
- Fix starts only after the recovery child ends (A8 8.1, A9 9.2); nothing is pushed before sandbox and policy pass (A8 8.4, A9 9.9).
- Critic model differs from the main model (AGENTS, A9 9.2 extends it to the fixer); A8 uses "other model" and does not contradict.
- `critic_review` writes `check_result` kind = critic in A8 8.2 and A9 9.8.

## Findings

### WA-01 [High] The critic verdict is a stop gate in A9 but only "recorded" in A8, and A8 has no transition for it
- Where: A8 §8.4 State transition table, Incident "investigating | Diagnosis made | `result = cause_found`; …; the critic review is recorded (shown, not a vote, A5 SC-12)" → `diagnosed` ↔ A9 §9.1 "How the coordinator selects the next step": "Critic `escalate` or `no_verdict`, a second `revise` | Escalated"; A9 §9.8 "A `revise` or `escalate` can stop the automatic path."
- Conflict: A8 passes `investigating → diagnosed` when the critic review is merely *recorded*, and calls it "not a vote". A9 routes `critic escalate` and `no_verdict` to Escalated and makes a second `revise` an escalation. A8's only `investigating → escalated` trigger is "`result = inconclusive` … or a model or source failure after its retries"; there is no trigger for a critic `escalate`, `no_verdict` or failed evidence rule. Because A8 declares that "Any transition that is not in these tables is invalid", the critic gate A9 relies on cannot be implemented from A8.
- Proposed resolution: in A8 §8.4 change the `diagnosed` guard to "the critic verdict is `accept`"; add `investigating → escalated` for "critic `escalate` or `no_verdict`, or a second `revise`"; add a `revise` path (stay `investigating`, re-run investigator/diagnoser). Delete "not a vote" or limit it to authorization (A5 SC-12). Update Figure 3's guard label and log Q8.27.
- Fix side: A8 §8.3 (Figure 3), §8.4; A8 log Q8.27.

### WA-02 [High] A9 requires the critic to review every fix; A8's action workflow has no critic step, timeout or guard
- Where: A9 §9.2 table "Critic | agent | Reviews each diagnosis and each fix (section 9.8)."; A9 §9.9 "Which failures use a revision … a critic `revise`" ↔ A8 §8.2 "Action workflow" inventory (policy_check, sandbox_run, open_fix_pr, request_approval, read_decision, detect_merge, execute_action, reconcile_action, verify) and A8 §8.4 "testing → review": "Policy checks pass. Fix: the repro test passes, the existing suite passes, no new failure."
- Conflict: A9 makes the critic a reviewer of every fix and a fix `revise` a normal revision path. A8's action workflow has no critic activity, no `model_request` timeout for a fix review, no `check_result` row for it in the action flow, and none of the 11 guards before `applying` checks a critic verdict on the patch. A fix can therefore reach `review` and the human merge with only the sandbox and policy checks, which contradicts A9 9.2/9.8/9.9.
- Proposed resolution: add `critic_review` (kind = critic, `action_id`) to A8 §8.2 with a `model_request` timeout and to the `testing` guard in §8.4 ("fix: the critic verdict is `accept`"), and count it in §8.5. Or remove fix review from A9 9.2/9.8/9.9 and record the cut. Owner decision: add the step (recommended) / drop fix review in V1.
- Fix side: A8 §8.2, §8.4, §8.5; A9 §9.2/§9.8/§9.9 if the step is dropped.

### WA-03 [High] A8's `investigate` and `diagnose` activities are whole agent runs; A9 makes every model request and tool call its own activity
- Where: A8 §8.2 "investigate | incident (worker) | model_call, budget_entry, tool_call, evidence, hypothesis | model requests … read tool calls"; A8 §8.5 table "investigate, diagnose, critic_review (each model request) | `model_request` (180 s) | 2 (1 retry)"; A8 §8.5 "Schedule-to-close = attempts × the value + 1 min" ↔ A9 §9.1 "Each model request is one bounded activity"; A9 Appendix "Each model request and tool call is its own activity."
- Conflict: A8 describes `investigate` as one activity that makes model requests and read tool calls and writes hypotheses, then gives it the single-model-request timeout (180 s) and a 2-attempt cap (about 361 s schedule-to-close). A9's investigator is a ReAct loop with no round limit that may make several requests and many tool calls, each its own activity. Both readings cannot hold: either `investigate` is a long activity whose timeout and retry replay the whole loop, or it is one request and A8's "writes tool_call, evidence, hypothesis" row is wrong. A8's own note "Each model request and tool call is its own activity (A9 9.1)" sits beside the conflicting inventory row.
- Proposed resolution: rewrite A8 §8.2 to list the per-request activities (`investigate_request`, `diagnose_request`, `critic_review_request`, and `tool_call`) and keep `investigate` as the workflow step name, not an activity; state in §8.5 that each request has `model_request` 180 s / 2 attempts and each tool call `source_read` 30 s / 3 attempts, and that the loop is bounded only by the A9 §9.10 budgets.
- Fix side: A8 §8.1 (Figure 2), §8.2, §8.5.

### WA-04 [Med] The `diagnosed` guard restates the evidence rule more weakly than A9 9.7
- Where: A8 §8.4 "the hypothesis has at least one supporting and no open contradicting evidence item; every required source is collected or marked missing" ↔ A9 §9.7 evidence rule table: "At least 2 supporting evidence items from 2 different sources", "Every required source collected, or missing and not critical", "Confidence at least 0.7 after the cap".
- Conflict: A8's literal guard passes `cause_found` with one supporting item, a missing critical source, and no confidence floor. It then adds "Exact rule: the A9 9.7 evidence rule", so the artifact contradicts itself, and A8's log Q8.27 records the weak version as the decision. A builder who implements the stated guard admits diagnoses that A9 escalates.
- Proposed resolution: replace the A8 guard text with the four A9 conditions (or "the A9 9.7 evidence rule" with no restatement) and align log Q8.27 and the Figure 3 label.
- Fix side: A8 §8.3 (Figure 3), §8.4; A8 log Q8.27.

### WA-05 [Med] "A budget that runs out sends the incident to Escalated" has no A8 state transition
- Where: A9 §9.1 "A budget that runs out sends the incident to Escalated."; A9 §9.9 "If the budget ends first, the loop stops and the incident escalates."; A9 §9.10 "Any limit in Figure 8 is reached" → stop and escalate ↔ A8 §8.4 trigger list: "`result = inconclusive` … or a model or source failure after its retries" (investigating), "An action ends `blocked` …" (remediating); A8 §8.2 mentions budgets only as a `budget_entry` write.
- Conflict: A8's transition table is exhaustive ("Any transition that is not in these tables is invalid") and contains no budget trigger, yet A9's main loop stop is the per-incident budget. This matters most in `remediating`: the fixer revisions after a failed sandbox run consume the same 30 requests and USD 10, and A9 stops on that, but A8 only escalates on an action end state. The workflow, which A9 says enforces the budget, has no defined state change for it.
- Proposed resolution: add "A9 §9.10 limit reached (model requests, tool calls, cost, tokens, time)" as a trigger on `investigating → escalated` and `remediating → escalated`, and a line in A8 §8.1 that the coordinator checks the limits after every step and records the exhausted limit in the escalation event.
- Fix side: A8 §8.4, §8.1.

### WA-06 [Med] A9 treats 20 min as the incident limit; A8 says 20 min is the investigation phase and the incident deadline is 60 min
- Where: A9 §9.10 Figure 8 "One incident: … 20 min to diagnose (A4 NFR-05)" and stop row "the time limit is reached (A4 NFR-05)" ↔ A8 §8.5 "`limits` (phase 1 5 min, investigation 20 min, incident 60 min)"; A8 §8.5 `model_request` "Never longer than the time left before the incident deadline (A10 10.7)".
- Conflict: A9 names 20 min at incident scope and never mentions a 60 min incident deadline or a 5 min phase 1. A8 names 20 min for investigation only and 60 min for the incident, and calls the latter the deadline that caps each model request. The fixer revisions in A9 §9.9 run after recovery; under A9's stop they would hit the 20 min limit, while A8 allows them until 60 min. Neither artifact says which clock bounds the fix phase, so the stopping behaviour is undefined.
- Proposed resolution: state the scopes in A9 §9.10/Figure 8 ("investigation 20 min; incident 60 min, A8 §8.5") and cite the deadline in the fixed-response-time rule; or change A8 to a single 20 min incident limit. Owner decision.
- Fix side: A9 §9.10 and Figure 8; A8 §8.5 if the 60 min limit changes.

### WA-07 [Med] `cancel` ends `cancelled` in A8 but appears under "Stop and escalate" in A9, which has no `cancelled` end state
- Where: A9 §9.10 "Stop and escalate … the signal `cancel` or `take_over` arrives (A8 8.7)" ↔ A8 §8.7 table "Before admission (`queued`) … cancelled"; "During investigation or diagnosis … cancelled"; "An action is in `proposed`, `testing` or `review` … cancelled"; only a write in progress gives "escalated, never cancelled".
- Conflict: A9 has two end conditions in its text (Escalated, and silently Diagnosed→actions) and no `cancelled` state; it classifies every `cancel` as escalation. A8's common case (cancel before any write) ends in `cancelled`, not `escalated`. A9 also omits the `resolve` signal that is the only exit from `escalated` to `resolved`, so its "the incident always ends with a human" cannot be mapped onto A8's machine.
- Proposed resolution: change the A9 row to "`cancel` before a write → `cancelled`; `cancel` during a write or `take_over` → `escalated` (A8 8.7)", and name `resolved`/`cancelled` where A9 describes end states (Figure 1 escalated box, Figure 8 caption).
- Fix side: A9 §9.10, Figure 1, Figure 8.

### WA-08 [Med] A9 puts "open PR" among the executor's writes and never states that a fix has no Execute step
- Where: A9 §9.4 Figure 6 "Write tools | redeploy, config restore, open PR: executor"; A9 §9.2 Figure 4 "Executor | only production writer"; A9 §9.9 "the executor creates the branch and the pull request only after the sandbox and the policy checks pass (A8 8.4)" ↔ A8 §8.6 "the human approver merges the pull request. The platform never merges and never starts a deployment for a fix."; A8 §8.1 Figure 2 "The fix child skips Execute: the existing CI/CD deploys the merge."
- Conflict: A9 classifies opening a pull request as a write of the "only production writer" and ends the fix at PR creation. It never records the human merge, the CI/CD deployment, or the verification that A8 8.1/8.6/8.4 requires; its fix review criteria (9.8) stop at diff, scope, undo path and test plan. A reader of A9 alone concludes that the executor deploys the fix, which A8 explicitly forbids, and loses the approval-to-merge handoff.
- Proposed resolution: in A9 §9.2/§9.4 separate "repository write (branch + pull request)" from "production write"; add "A fix has no Execute step: the human approver merges, the existing CI/CD deploys, and `detect_merge` plus verify confirm it (A8 8.6)"; add the CI/CD result to the fix review criteria in §9.8.
- Fix side: A9 §9.2, §9.4 (Figure 6), §9.8, §9.9.

### WA-09 [Med] "3 attempts" counts model calls in A8 but output attempts in A9; the combined cap is undefined
- Where: A8 §8.5 "investigate, diagnose, critic_review (each model request) … 2 (1 retry)"; "Malformed output: the workflow asks again with the parse error, at most 3 attempts (A4 QR-04)" ↔ A9 §9.3 "At most 3 attempts in total, then escalate"; A9 §9.10 Figure 8 "One output: 3 attempts after malformed output or a bad evidence ID".
- Conflict: one A8 output can consume 2 transport attempts on each of 3 malformed re-prompts, up to 6 model calls, while A9's "3 attempts in total" reads as the total number of model calls for that output. A9 also says "Every attempt counts toward the budget" without defining attempt. The only shared bound is the 30-request incident budget, so the retry arithmetic and the cost model differ between the two artifacts.
- Proposed resolution: define the terms once in both: "attempt" = one model call (2 allowed, A8 §8.5); "output attempt" = one re-prompt after a schema or evidence-ID failure (max 3, A9 §9.3). State the product (up to 6 calls) or state that a timeout retry is not a new output attempt, and make Figure 5/8 use the same word.
- Fix side: A8 §8.5; A9 §9.3, §9.10.

### WA-10 [Med] A9's code-mode script has no A8 activity, timeout, heartbeat or retry rule
- Where: A9 §9.4 "The investigator has one tool, `run_code(code)` … The script runs in Pydantic Monty in the worker … with time and memory limits"; A9 Appendix open item "Monty version pin, script time and memory limits" ↔ A8 §8.5 "Every other value is fixed or derived from these 6" (model_request, source_read, sandbox_test, production_write, deploy_wait, watch_period); A8 §8.2 inventory has no script activity.
- Conflict: A8's rule is that every outside call is an activity with a start-to-close, attempts, schedule-to-start and heartbeat, and that the six settings cover all other values. The model-written script is a new execution step inside the model loop with no activity row, no timeout and no failure behaviour in A8, and A9 defers its time and memory limits to Layer 12/13. A hung or memory-hungry script would have no A8 timeout to fire, and the incident would not reach the A8 escalation paths.
- Proposed resolution: name the script run in A8 §8.2 (a `code_mode` activity, or a bounded part of the tool-call activity) with a start-to-close value (7th setting or derived from `source_read`/`model_request`), a heartbeat and a max-attempts rule; put the same numeric limit in A9 §9.4 and keep L9-A7 as its validation.
- Fix side: A8 §8.2, §8.5; A9 §9.4.

### WA-11 [Med] The `not_change` path has no A8 transition and A8 gives a different reason for the same escalation
- Where: A9 §9.2 Recovery map "For `cause_kind = not_change` it returns no action. The incident escalates with the diagnosis and the recommended action (A1 1.5, A8 8.4)." ↔ A8 §8.4 "diagnosed | No action is proposed | The policy finds no safe action | escalated". A8 contains no `cause_kind`, `recommended_action` or `not_change`.
- Conflict: A8 attributes the `diagnosed → escalated` move to a policy result, while A9 says it comes from the cause kind before any policy check. The A1 1.5 fixed requirement (diagnose, recommend, escalate when nothing can be reverted) is therefore invisible in A8's machine, and A8's `notify`/escalation record names no field that carries `recommended_action` to the human, although A9's escalated box promises the human sees it.
- Proposed resolution: add to A8 §8.4 `diagnosed → escalated` the trigger "`cause_kind = not_change`; the recovery map returns no action", and name the A7 `diagnosis.recommended_action` field as part of the escalation notice; keep the "no safe action" row for the change case.
- Fix side: A8 §8.4 (and Figure 3 escalation label if needed).

### WA-12 [Med] A9's consistency appendix says one agent holds another and that there is no fixer retry
- Where: A9 Appendix "Consistency with Artifacts 3, 4, 6, 7 and 8": "…the diagnoser component holds the investigator and diagnoser agents; no fixer retry." ↔ A9 §9.1 "Agents never call each other"; A9 §9.9 "At most 3 fix revisions, so at most 4 fixer outputs for one diagnosis."
- Conflict: the appendix restates the rejected nesting (an agent containing another agent) and the pre-2026-11-28 no-retry rule, both of which the artifact body replaced. This is the one place in A9 that contradicts hub-and-spoke, and it also contradicts the fix revision policy the same artifact records.
- Proposed resolution: replace the row with the current state: "baseline context, disproving tests and the A3 checks; the A4 limits plus 30 model requests; four agents under the code coordinator (hub and spoke); up to 3 fix revisions (9.9)."
- Fix side: A9 Appendix.

### WA-13 [Med] A9's conversation log still records 30 tool calls and 10 GPU-minutes; the artifact and AGENTS say 100 and 20
- Where: A9 log Q9.38 "**30 model requests**, **30 tool calls** (A4 NFR-06), 10 GPU-minutes"; A9 log assumptions "L9-A5 | 30 model requests per incident (new) and 30 tool calls (A4 NFR-06)" ↔ A9 §9.10 "100 tool calls (A4 NFR-06) … USD 10 or 20 GPU-minutes"; A9 Appendix L9-A5 "30 model requests and 100 tool calls"; AGENTS "100 tool calls … 20 GPU-minutes".
- Conflict: the log is the source of record for the acceptance check, and its Q9.38 row and L9-A5 assumption table still carry the pre-2026-11-21 limits. A reader reconciling the artifact with the log sees two budget sets, and the artifact's 100-call limit has no log row that states it except the later review note.
- Proposed resolution: update log Q9.38 and the L9-A5 row to 100 tool calls and 20 GPU-minutes, with a pointer to the 2026-11-21 review row that changed them.
- Fix side: A9 log (Q9.38, assumptions table).

### WA-14 [Low] A8 gives two intervals for the unknown-outcome lookup: 30 s and 1 min
- Where: A8 §8.9 "The lookup runs again every 30 s while a pipeline run is in progress"; Figure 6 "Wait 30 s, then look again" ↔ A8 §8.5 "reconcile_action | `source_read` (30 s), every 1 min"; A8 Open items "lookup every 1 min"; A8 log 2026-12-01 "L8-A2 closed … with a lookup every 1 min".
- Conflict: the figure and the 8.9 limit row say 30 s; the timeout table and the recorded Layer 11 decision say 1 min. Figure and text disagree inside one artifact.
- Proposed resolution: make §8.9 and Figure 6 say 1 min and repeat the value once (in §8.5).
- Fix side: A8 §8.9, Figure 6.

### WA-15 [Low] A9 cites A8 8.6 for the fix revision rule; it lives in A8 8.4
- Where: A9 §9.9 row label "Decision (changes A8 8.6; Layer 11)"; A9 Appendix "A8 8.6 (fix retry rule, changed by Layer 11)" ↔ A8 §8.4 "A fix revision: the earlier fix action ended `blocked` and fewer than 3 revisions are used"; Figure 4 "fix: new action with feedback, up to 3 times (A9 9.9)"; A8 Appendix "A8 8.4 and Figure 4 updated".
- Conflict: A8 8.6 is "Approval wait design" and holds no revision rule; the rule A9 changed is in A8 8.4. The cross-reference sends the reader to the wrong section.
- Proposed resolution: change both A9 references to "A8 8.4".
- Fix side: A9 §9.9, Appendix.

### WA-16 [Low] A9 labels the incident budget row "L11-A2", an assumption that A9 does not define
- Where: A9 §9.9 "Every fixer run counts toward the 30 model requests and the USD 10 limit of the incident…" label "Assumption L11-A2" ↔ A9 Appendix assumptions list has L9-A1, A3, A4, A5, A6, A7 only; the limit itself is L9-A5 and A2 2.4.
- Conflict: the label points to a Layer 11 assumption that is not in this artifact and does not own these values, so the traceability check cannot be completed from A9.
- Proposed resolution: label the row `Assumption L9-A5` (and cite A2 2.4 for the values), or add L11-A2 to the note if Layer 11 really owns it.
- Fix side: A9 §9.9.

### WA-17 [Low] A8's appendix still records a 60 s model-request timeout
- Where: A8 Appendix "A8 8.5: fixed 60 s start-to-close for each model request → A10 10.7: the timeout is the smaller of 60 s" ↔ A8 §8.5 `model_request` "180 s"; A9 Figure 3 "180 s (setting), 1 retry".
- Conflict: the appendix row predates the 2026-11-22 change to 180 s, so A8 records two values for the same timeout and disagrees with the A9 value it is supposed to have updated.
- Proposed resolution: change the row to 180 s and to "the smaller of `model_request` and the time left before the incident deadline".
- Fix side: A8 Appendix.

### WA-18 [Low] A9 log Q9.1 still says self-hosted models are the V1 default
- Where: A9 log Q9.1 "V1 uses self-hosted open-weight models through the one inference gateway" ↔ AGENTS standing decision "V1 uses **one approved cloud provider by default** … self-hosted … by configuration only"; A9 Figure 1 "Models — cloud by default".
- Conflict: the log row states the superseded default. The same log corrects it in the 2026-11-21 review row, but Q9.1 remains the row a reader checks first.
- Proposed resolution: amend Q9.1 to "cloud provider by default; self-hosted open-weight models by configuration only (A2, revised 2026-11-21)".
- Fix side: A9 log Q9.1.

### WA-19 [Low] A9 says the tool timeout is per source; A8 has one `source_read` value
- Where: A9 Figure 3 "Tool call | timeout for each source (A8 8.5)"; A9 log Q9.18 "per-source values from `platform_setting.source_timeouts`" ↔ A8 §8.5 `source_read` "30 s | Every read: evidence sources, Git, MCP tools, the pull request, pipeline and config-store lookups"; A8 log 2026-11-22 "`source_timeouts` … removed (A7)".
- Conflict: "for each source" and the log's per-source setting imply configurable values per source, which A8 deliberately replaced with one value for all reads. The figure wording and the log are stale.
- Proposed resolution: change the A9 figure label to "`source_read` timeout (A8 8.5)" and note the removal in log Q9.18.
- Fix side: A9 Figure 3, log Q9.18.

### WA-20 [Low] "Undo path" (A9 fixer output) and "undo action" (A8 new approved action) are two concepts with one name
- Where: A9 §9.2 "Its output is … the undo path and the test plan"; A9 §9.8 fix criteria "The fix has an undo path" ↔ A8 §8.4 "The undo is a new action with its own approval (`undoes_action_id`)."; A8 §8.7 "An undo is a separate action with its own approval."
- Conflict: A9's undo is text inside a patch; A8's undo is a new `action` row with an approval and an executor write. The shared word makes the fixer's undo plan look like an executable rollback, which it is not.
- Proposed resolution: call the fixer's output a "rollback plan" in A9 9.2/9.8 and keep "undo action" for the A8 action.
- Fix side: A9 §9.2, §9.8.

### WA-21 [Low] A9 9.7 says nothing reads `recommended_action`; 9.2 says the escalation carries it
- Where: A9 §9.7 "`recommended_action` … It is advice for the human. No action, approval or executor reads it." ↔ A9 §9.2 "The incident escalates with the diagnosis and the recommended action".
- Conflict: the two statements can both be true (the human reads it, no gate does), but "No action … reads it" beside "escalates with … the recommended action" reads as a contradiction and leaves the escalation notice's content undefined.
- Proposed resolution: change 9.7 to "Only the escalation notice and the human read it; no action, approval or executor reads it."
- Fix side: A9 §9.7.

## Already known, do not re-report
- **H2 (PROGRESS, open):** the ChatGPT pass on every layer is not done; both artifacts have acceptance check 4 unticked ("the ChatGPT pass is not done yet") and the "Where Claude and ChatGPT disagreed" section pending. Not re-reported.
- **PROGRESS open item (Rinisha, Layer 13):** confirm `deploy_wait` 30 min and how the existing CI/CD reports the deployment of a merged commit — related to WA-08, but the deploy reporting question is already owned.
- **PROGRESS open item (Rinisha, Layer 11):** fix-approval "no answer" rule in A1 text — approval timing gap already owned; A8 8.6 and A9 do not add a conflicting rule.
- **A8 log open items (owned):** L8-A1 history size and L8-A3 timeout values (Layer 12-B), queued-age and schedule-to-start alert routing (Layer 12-A), replay test histories (Irfan, 12-D), PostgreSQL backup and restore (Dhanush, 12-C). Not re-reported.
- **A9 log open items (owned):** exact model IDs (Layer 13), injection detector method (Layer 10/12), evaluation harness and final targets L9-A4–A6 (Irfan/Dhanush, Layer 12), PydanticAI/Temporal spike L9-A3 (Layer 13), Monty limits and code-mode comparison L9-A7 (Layer 12/13), policy gate rules and F7 (Rinisha, Layer 11). WA-10 only asks A8 to give the script a timeout; the Monty safety question stays with L9-A7.
- **AGENTS standing decision:** 3 concurrent incidents, single tenant, Python only, Docker — not contradicted in the files read; not re-reported.
