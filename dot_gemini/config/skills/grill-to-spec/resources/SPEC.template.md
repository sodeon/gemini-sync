---
spec_version: 1
topic: "<kebab-case-topic>"
status: "ready"
updated_at: "YYYY-MM-DD"
---

# SPEC: <Feature / System Title>

> **How to edit & re-run**: Change any `Answer:` below (optionally set `Status: edited`), save this file, and tell Antigravity:
> `請依這份 SPEC.md 的修改重跑 grill-to-spec，只重問受影響的下游決策。`

## 1. Context & Goal
- **Problem Statement**: <1–3 sentences describing the problem and desired outcome.>
- **Verified Codebase Facts**: <Key facts discovered from inspecting existing files so they aren't re-asked.>
- **Explicit Non-Goals**:
  - <Out-of-scope item 1>
  - <Out-of-scope item 2>

---

## 2. Editable Decision Ledger

<!-- Edit the `Answer:` line of any decision to steer a partial re-run. Keep IDs (`D-01`, `D-02`, ...) stable. -->

### D-01: <Short Decision Title>
- **Status**: `locked` <!-- locked | edited | needs-review -->
- **Depends On**: `none` <!-- comma-separated upstream IDs, e.g. D-01, D-02 -->
- **Question**: <Exact design question resolved>
- **Answer**: <Final chosen answer — edit this line to trigger a diff re-run>
- **Alternatives Rejected**: <Brief list of rejected options>
- **Rationale**: <Why this option was chosen>

### D-02: <Short Decision Title>
- **Status**: `locked`
- **Depends On**: `D-01`
- **Question**: <Exact design question resolved>
- **Answer**: <Final chosen answer — edit this line to trigger a diff re-run>
- **Alternatives Rejected**: <Brief list of rejected options>
- **Rationale**: <Why this option was chosen>

---

## 3. Synthesized Specification

### Functional Requirements
- [ ] <Requirement derived from D-01..D-xx>

### Interfaces / Data Contracts
- <API endpoints, schemas, CLI flags, file formats, or UI contracts>

### Edge Cases & Failure Modes
- <Edge case> → <Expected handling>

### Security, Permissions & Cross-Platform Constraints
- <Auth, secrets, OS compatibility, performance bounds>

---

## 4. Verification & Acceptance Criteria
- [ ] <Concrete automated test or command that proves correctness>
- [ ] <Manual check or acceptance criterion>

---

## 5. Revision Log
- **v1 (YYYY-MM-DD)**: Initial specification locked via `grill-to-spec`.

---

## Snapshot (Machine Diff Anchor — Do Not Edit)

| ID | Locked Answer |
| :--- | :--- |
| `D-01` | <Exact copy of D-01 Answer at last locked version> |
| `D-02` | <Exact copy of D-02 Answer at last locked version> |
