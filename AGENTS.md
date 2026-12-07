# AGENTS.md

Guidance for any coding agent (Claude Code, Codex, Cursor, ChatGPT, and others) and for human contributors working in this repository. Claude Code reads it directly (checked with Claude Code 2.1.322), so the repo has no `CLAUDE.md`.

## What this repo is

A **design-spec repository** for an AI SRE (incident alert → diagnosis → approved, verified recovery). There is no application code, build, lint or test yet. The work is producing 13 layered specification artifacts that follow the *AI SRE Engineering Worksheet* (a PDF that is **not** in the repo — the owner attaches it from a local path). Implementation is planned in Layer 13.

Owner: **Dhanush**. This is Dhanush's own project, not a team project: he owns every layer, every spec and all code, and merges every PR. Dependency order is in `specs/work-split.md`; the prompt used to drive a session is `specs/starter-prompt.md` — read it before working on any layer, it defines the working method.

## Layout and flow

```
specs/layer-NN-<name>/
  conversation-log.md      one row per agent conversation + assumptions table
  artifact-N-<name>.html   the layer's artifact (standalone HTML)
```

- `PROGRESS.md` is the only place status is tracked (layer status, review findings, open items carried across layers). Update it whenever a layer moves. Review notes live in `specs/reviews/`; layer prep notes in `specs/layer-NN-*/prep-notes.md`.
- A layer may start only when every artifact it is **Built from** exists (table in `work-split.md`). Read all of those artifacts first and stay consistent with them; record any conflict as an explicit decision.
- Reference scenario every layer must stay consistent with: Python web app, a deployment changes a config value, HTTP 500s, monitoring detects it.

## Working method (per layer)

1. Go one lettered worksheet section at a time (A, B, C…): list its questions, take the team's answers, then clarify, challenge assumptions and point out gaps. Keep it V1-simple; defer anything belonging to a later layer by naming that layer.
2. After each section, append rows to `conversation-log.md`: `Questions | Agent | Conversation link | Decision reached | Open unknowns and owner | Artifact section`. Agent is `C` (Claude), `G` (ChatGPT), or both, as the worksheet says. Keep the "Where Claude and ChatGPT disagreed" section.
3. Every assumption is **provisional**, with an ID (`L<N>-A<k>`), an owner (Dhanush), and a validation condition. From Layer 2 on, every item carries exactly one label: **Fixed requirement** (with source), **Decision** (with rationale), or **Assumption**.
4. When all sections are done, build the artifact HTML.

## Artifact HTML rules

- Structure, in this order: title + "Built from"; header table (Team, Breakout room, Date, Members); required-sections table (`Required section | Questions this section answers | Done`); the required sections with the worksheet's **exact** names and order (do not invent sections); "Acceptance checks before submission" in the worksheet's exact words; Reviewed by / Date; then an Appendix for assumptions and decisions (never between sections).
- Before calling an artifact done, check it against the acceptance checks and report which are still open.
- Copy the `<style>` block from the latest artifact (`specs/layer-02-…/artifact-2-…html`) so all artifacts share one look: CSS variables on `:root`, light mode only (`color-scheme: light`, no dark-mode override for now), `.sec` section badges, `.qs` "Answers: Q…" lines, `.L .F/.D/.A` label chips, `.note`/`.no` callouts, and `.fig` wrappers for diagrams.
- Diagrams are inline SVG using the shared `svg .box/.hum/.bad/.okb/.uc/.ln/...` classes (colours come from the CSS variables). Each diagram gets a number and a caption (`.cap`, placed **below** the `.fig` card, not inside it), uses the type that fits (use case, swimlane, sequence, state machine, component, ER, flowchart, deployment), and must not just repeat the text.
- The diagrams must explain the artifact on their own. A reader who looks only at the figures must get the core design and its key details: the main flow, the decisions, the limits and numbers (timeouts, counts, thresholds), the failure and escalation paths, and what is out of scope. Start each artifact with an "at a glance" Figure 1 that summarizes the whole artifact, then give each major section a figure for its own details. Before calling an artifact done, read only its figures and captions and check that nothing important is missing. Also check the layout in print preview: no overlapping labels, no text outside its box, no lines through boxes.
- Writing style: ASD-STE100 Simplified Technical English (≥80%): sentences of ~20 words or fewer, one idea per sentence, active voice, "must" for rules, one term per meaning used consistently, no idioms/filler/marketing words. Prefer tables and lists for rules, steps and comparisons.
- The artifact holds only content for its reader. Do not state the writing style, the review process, file paths of review notes, or screen-only hints (hover, scroll) in it; traceability stays in the log and the Appendix.
- Print/PDF: the shared `<style>` has print rules. Scroll frames expand, wide tables and SVGs shrink to A4 width, and the ERD (`.fig.erd`) prints on its own A3 landscape page. Check a new artifact with Chrome print preview before calling it done.
- Combined PDF: `python3 tools/build_reader_pdf.py` writes a compact "reader edition" of all artifacts to `build/` (git-ignored). It drops the header table, the required-sections table and the tail (acceptance checks, Reviewed by, Appendix), uses a compact print style and short label chips, and ends with the PROGRESS.md open items. It never changes the source HTML. Needs Google Chrome and `pypdf`.

## Standing decisions to respect (from A1/A2)

- Layer 1 names no technology. Technology appears from Layer 2 on, each with its assumption recorded.
- Incident data must not go to an external party that the organization has not approved. Organization-approved hosted tools (monitoring, Git, CI/CD, error tracker, chat) are allowed through allow-listed network rules (A2 2.7). Models (revised 2026-12-06): V1 uses **two approved cloud providers by default**: Anthropic for the main model and OpenAI for the reviewer model (other providers by configuration). Self-hosted open-weight models on existing GPUs are an option **by configuration only**. All model access goes through one inference gateway. A provider change needs a platform admin only (no second admin, risk accepted in A5 AB-19; audit event written); key in the secret store, host on the egress allow list, redaction before every call. No CPU fallback and no automatic fallback between providers (inference down → halt and escalate). Reviewer model must differ from the investigator, diagnoser and fixer models (409 on a setting change; the platform refuses to start if equal) (A2 2.1, 2.5, A5 SC-24, A6 ADR-06).
- Cancel and take-over stop an incident within 10 s: the workflow cancels the running step at once; only a production write already applying finishes and is verified (A4 FR-14, A8 8.7). During a PostgreSQL outage, cancel and take-over return 503 with `Retry-After` instead (decision 2026-12-07).
- Budgets per incident (provisional, A2 2.4): USD 10 with the cloud provider, or 20 GPU-minutes with self-hosted models; 100 tool calls; 30 model requests; phase 1 5 min, investigation 20 min. These limits and the concurrent-incident limit are kept in the product's system settings (`platform_setting.limits`, A5 AST-9), set by a platform admin.
- Agent never touches production directly and holds no production credentials. All writes go through checks and human approval enforced outside the agent; recovery = redeploy the last known-good artifact through the pipeline (emergency path skips staging and QA, because that artifact already passed them) **or** restore the previous config version in the config store; fix = branch + PR, merged by the human approver (never the platform) and deployed by the pipeline. Only the executor calls the pipeline or the config store (A2 2.3, A5 SC-15).
- V1: single tenant, Python apps only, a dummy Python web application with simulated failures (no real incident data), CLI + HTTP API + web dashboard (served by the API, A6 ADR-11), Docker (no Kubernetes), modular monolith, PostgreSQL, 3 configurable concurrent incidents (queued by severity, then arrival).

## Reading the worksheet

The PDF has 72 pages. Each layer is its questions, then a conversation-log template page, then the artifact sheet (required sections + acceptance checks). Layer start pages: L1 3, L2 7, L3 11, L4 16, L5 21, L6 25, L7 30, L8 36, L9 41, L10 47, L11 53, L12 60, L13 67. If your agent cannot read the PDF directly (no `pdftotext`/`pypdf` installed), extract the text with macOS PDFKit:

```sh
osascript -l JavaScript -e 'ObjC.import("PDFKit");
var d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath("<path to worksheet.pdf>"));
var o=[];for(var i=10;i<15;i++)o.push(ObjC.unwrap(d.pageAtIndex(i).string));o.join("\n")'
```

## Git

Contributors without write access work from a fork. Remotes: `upstream` = `dhanush-builds-ai/ai-sre` (team repo), `origin` = the contributor's fork. Work on a branch, sync with `git fetch upstream && git rebase upstream/main`, and open a PR with `gh pr create --repo dhanush-builds-ai/ai-sre --base main`.
