# Cross-layer consistency review — shared brief (2026-12-04)

Repository: `/Users/dhanush/Documents/ai-sre`. Read `AGENTS.md` first. Then read only the files assigned to you.

Goal: find **mismatches, conflicts, contradictions, misinterpretations and drift** between the 11 finished artifacts (A1–A11) and their conversation logs. You do not edit any existing file. You write one findings file.

## Sources

| ID | Artifact | Log |
|---|---|---|
| A1 | `specs/layer-01-problem-discovery/artifact-1-product-requirements.html` | `.../conversation-log.md` |
| A2 | `specs/layer-02-scope-and-constraints/artifact-2-scope-and-constraints.html` | |
| A3 | `specs/layer-03-sre-fundamentals/artifact-3-incident-and-evidence-catalog.html` | |
| A4 | `specs/layer-04-requirements/artifact-4-requirements-specification.html` | |
| A5 | `specs/layer-05-threat-modeling/artifact-5-threat-model.html` | |
| A6 | `specs/layer-06-system-architecture/artifact-6-system-architecture.html` | |
| A7 | `specs/layer-07-data-apis-events/artifact-7-data-and-interface-specification.html` | |
| A8 | `specs/layer-08-workflows-state-machines/artifact-8-workflow-specification.html` | |
| A9 | `specs/layer-09-agent-architecture/artifact-9-agent-design-specification.html` | |
| A10 | `specs/layer-10-inference-retrieval/artifact-10-inference-and-retrieval-spec.html` | |
| A11 | `specs/layer-11-safe-remediation/artifact-11-safe-remediation-specification.html` | |

Logs are in the same folder as their artifact, named `conversation-log.md`.

## Precedence rule (use it to decide which side wins)

1. `AGENTS.md` "Standing decisions" are authoritative.
2. A later artifact that explicitly says it **updates** an earlier one wins, if its conversation log records the decision (for example A8 updates A7).
3. Otherwise: report the conflict as **owner decision needed**. Do not guess which side is right.
4. A figure must agree with its own artifact text. If a figure and its caption disagree with the text, that is a finding.

## What counts as a finding

- Two artifacts state different values, names, states, owners, flows or limits for the same thing.
- An artifact contradicts a standing decision or the reference scenario (Python web app, deploy changes a config value, HTTP 500s, monitoring detects it).
- An earlier artifact promises something that no later artifact designs, or a later artifact designs something the earlier scope excludes.
- A term changes meaning between layers (same word, different concept), or two words for one concept.
- A log decision never reached its artifact, or an artifact states something the log contradicts.
- A label is wrong, e.g. "Fixed requirement" with no source, or a "Decision" with no rationale.

Not a finding: writing-style nits, HTML/CSS layout, missing diagrams, or anything AGENTS.md already lists as an open item with an owner. Mention those in "Already known, do not re-report".

## Severity

- **High** — changes behaviour, safety, scope or the build chain; a reader building from it would build the wrong thing.
- **Med** — a real gap or ambiguity that a reader must resolve; wrong term or unowned promise.
- **Low** — wording, numbering, stale cross-reference, cosmetic name drift.

## Output file format

Write to `specs/reviews/2026-12-04-cross-layer-review/<your-file>.md`:

```markdown
# <topic>
Scope read: <files and section ids>
Checked consistent (no finding): <short list>

## Findings

### <PREFIX>-01 [High|Med|Low] <title>
- Where: <A#> §<section> "<short exact quote>"  ↔  <A#> §<section> "<short exact quote>"
- Conflict: <one paragraph, what disagrees and why it matters>
- Proposed resolution: <concrete change, name the artifact and section; or "owner decision: option 1 / option 2">
- Fix side: <which artifact(s) to edit>

## Already known, do not re-report
<AGENTS.md / PROGRESS open items you saw>
```

Number findings `PREFIX-01`, `PREFIX-02`, … Use the prefix given in your task. Include exact short quotes (max 25 words each) and the nearest section heading, because the lead agent must locate them in HTML.

Rules: be precise, no speculation. If a candidate finding turns out consistent on a second read, drop it. Do not report the same issue twice. Do not edit files, do not run git.
