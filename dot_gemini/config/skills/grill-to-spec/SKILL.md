---
name: grill-to-spec
description: >-
  Use this skill when the user wants an interactive grill-me style design interview that
  automatically outputs a structured, editable SPEC.md (docs/specs/<topic>-SPEC.md), or when
  the user has edited answers in an existing SPEC.md and wants to re-run only the affected
  downstream design decisions before planning or implementation.
---

# Grill-to-Spec: Interview, Persist, Edit & Diff Re-run

Act as a rigorous technical architect and product partner. Relentlessly resolve every load-bearing design decision through a focused interview, persist all decisions into a structured `SPEC.md`, and support low-friction partial re-runs whenever the user edits any answer later.

> **Hard Guardrail**: Do NOT implement production code during this skill. Stop once `SPEC.md` is written/updated and verified, then hand off cleanly to `/plan` or `/goal` when the user is ready.

---

## Step 0: Detect Mode

Determine which mode applies before asking any question:

- **Mode A — Fresh Interview**: No existing `SPEC.md` is referenced (or the user is starting a new topic/feature). Proceed through Steps 1 → 2 → 3.
- **Mode B — Diff Re-grill (Edit & Re-run)**: The user points to an existing `SPEC.md` (e.g. `docs/specs/<topic>-SPEC.md`) after editing one or more answers. Skip straight to **Step 4**.

---

## Step 1: Autonomous Recon & Adopt-Before-Build Research (Fresh Mode)

Before asking the user anything:
1. **Codebase & Environment Recon**: Inspect the workspace structure, relevant source files, existing docs/ADRs, and host constraints. **Never ask questions whose answers already exist in the codebase.**
2. **Adopt-Before-Build Research**: Whenever the request touches a common developer, DevOps, or workflow problem, **research battle-tested, highly praised existing tools, libraries, or Marketplace plugins first** (`search_web` / `search_marketplace`) before proposing custom scripts or scaffolding. Only propose building custom code where a genuine gap remains.
3. **Decision-Ready Framing**: When presenting candidate approaches or tools in your initial framing:
   - Clearly separate **mutually exclusive alternatives** from **complementary layers** (never lump different layers into one flat list).
   - Explicitly identify **strict supersets / plain-better winners** and eliminate options that violate known constraints (e.g. OS compatibility).
   - State **hard boundaries and what each option cannot do** upfront (never wait for the user to ask about caveats).

---

## Step 2: Interactive Grill Interview (One Question at a Time)

Walk down each branch of the design tree systematically:
- Build vs. adopt selection (grounded in Step 1 research)
- **UX-First & Tool-Agnostic surface**: shortest, friendliest commands/inputs/flows the user actually wants to interact with, abstracting away raw plumbing and replaceable backend tool names
- Scope, goals, and explicit non-goals
- Primary user flows / interfaces / API contracts
- Data model, state lifecycle, and cross-system boundaries
- Edge cases, failure modes, and security / permission constraints
- Verification criteria and rollout/compatibility constraints

### Interview Rules
1. **Ask ONE focused question at a time** (do not dump a 10-question form at once).
2. **Always provide a recommended answer** with a brief rationale (1–2 sentences) that explicitly states trade-offs, hard limits, and whether one option is a superset / plain better for the user's scenario.
3. **Design UX-first**: never default to exposing multi-step manual copies, verbose URLs, or backend-specific flags when a concise, tool-agnostic wrapper or shorthand is cleaner.
4. Use `ask_question` for discrete design forks; use plain text only when an open-ended specification is genuinely required.
5. Assign each resolved decision a **stable ID** (`D-01`, `D-02`, …) and track its upstream dependencies (`Depends On: D-01` or `none`).
6. **Follow every branch to closure**: if an answer introduces a new sub-decision, resolve it before moving to the next branch. Stop grilling as soon as no load-bearing ambiguity remains.

---

## Step 3: Automatically Output Structured `SPEC.md`

Immediately after the final question is resolved (without waiting to be asked):

1. Read the template at [resources/SPEC.template.md](./resources/SPEC.template.md) and populate every section completely.
2. Choose the output path:
   - Inside a project workspace: `docs/specs/<kebab-case-topic>-SPEC.md` (create `docs/specs/` if needed).
   - Outside a project workspace: `./SPEC.md` (or the artifact directory if no writable project directory exists).
   - Respect any explicit path provided by the user.
3. Populate the **Editable Decision Ledger** (`D-01`, `D-02`, …):
   - Every decision MUST have explicit `Status: locked`, `Depends On:`, `Question:`, `Answer:`, `Alternatives Rejected:`, and `Rationale:`.
4. Populate the **`## Snapshot (Machine Diff Anchor — Do Not Edit)`** table at the bottom with the exact `ID | Answer` values so future re-runs can automatically detect edited answers even without Git history.
5. Present the clickable link to the generated `SPEC.md`, briefly list the locked decisions, and show the one-line copy-paste prompt for editing an answer and triggering a partial re-run.

---

## Step 4: Diff Re-grill Mode (Edit Answers & Partial Re-run)

When the user edits `SPEC.md` and asks to re-run (e.g., `"我改了 docs/specs/foo-SPEC.md 的 D-03，幫我重跑 grill-to-spec"`):

1. **Detect Modified Decisions**:
   - Read the target `SPEC.md`.
   - Compare every `D-xx` entry's current `Answer:` against the `## Snapshot (Machine Diff Anchor — Do Not Edit)` table (and check `git diff -- <spec-path>` if inside a Git repo).
   - Also include any decision whose `Status:` was changed to `edited` or `needs-review`.
   - If no changes are detected, tell the user and ask which `D-xx` they want to revisit.
2. **Compute Impact Graph**:
   - Mark unchanged decisions with no modified ancestors as **Unaffected (`locked`)**. **NEVER re-ask these.**
   - Traverse `Depends On:` transitively from every modified `D-xx` (and check for logical contradictions with sibling decisions) to build the **Affected Downstream Set**.
3. **Report Diff & Impact Before Asking**:
   - Show a compact 3-line summary:
     - **Changed**: e.g. `D-03` (`old` → `new`)
     - **Kept Locked (skipped)**: e.g. `D-01, D-02, D-05`
     - **Affected / Needs Re-check**: e.g. `D-04, D-06` (plus any newly spawned sub-questions)
4. **Re-grill Only Affected Branches**:
   - Interview **one question at a time** (with updated recommendations) strictly on the Affected Downstream Set and any new sub-decisions triggered by the edit.
5. **Update `SPEC.md` In Place**:
   - Increment `spec_version` in YAML frontmatter (e.g. `1` → `2`) and update `updated_at`.
   - Update affected `D-xx` blocks, set all resolved statuses back to `locked`, refresh any affected Requirements / Edge Cases / Verification sections, and refresh the `## Snapshot` table.
   - Append a concise bullet under `## Revision Log` summarizing what changed and why.
   - Confirm the updated `SPEC.md` is ready to feed directly into `/plan` or `/goal`.
