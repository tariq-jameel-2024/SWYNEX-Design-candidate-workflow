# SWYNEX-Design-candidate-workflow

**Full Stack Development Internship — Curriculum V2 / Task 01**
**Project:** Recruitment Portal (Simulated) — Candidate & Recruiter State Workflow
**Author:** Tariq Jameel

---

## 1. Overview & Objective

This repository delivers a deterministic **Candidate Application Workflow & Schema Validation Engine** for a simulated recruitment portal. It formally defines application lifecycle states (`pending`, `open`, `closed`), enforces role-based transition permissions across candidate-side actors (`owner`, `agent`, `requester`) and reviewer-side actors (`recruiter`, `viewer`), validates supplied synthetic records against a strict JSON Schema without silently mutating missing data, and executes reproducible verification tests.

---

## 2. Repository Structure

```text
SWYNEX-Design-candidate-workflow/
├── input/
│   ├── practice-data.csv          # Original supplied dataset (24 synthetic records, 5 fields)
│   ├── mock-input.json            # Original supplied JSON representation (24 objects)
│   ├── data-dictionary.csv        # Field definitions and units
│   └── validation-template.csv    # Original supplied validation test template
├── src/
│   ├── schema.json                # JSON Schema (Draft 2020-12) + state transition specification
│   └── workflow_engine.py         # Python 3 schema validator, permission engine & test runner
├── output/
│   ├── processed-workflow.csv     # Enriched original-to-output CSV preserving all source values
│   ├── processed-workflow.json    # Enriched JSON output with allowed next transitions per actor
│   └── validation-results.csv     # Completed validation results table (T01–T05)
├── evidence/
│   ├── validation-evidence.txt    # Captured console execution log proving test outcomes
│   └── workflow-diagram.svg       # Visual state machine & role permission diagram
└── README.md                      # Complete technical documentation, assumptions & limitations
```

---

## 3. State Machine & Role-Based Transition Permissions

### Lifecycle States
- **`pending`** *(Initial State — 10 records)*: Newly submitted application awaiting triage or candidate withdrawal.
- **`open`** *(Active Review — 9 records)*: Application actively under recruiter evaluation.
- **`closed`** *(Terminal State — 5 records)*: Immutable final state. No outgoing transitions are permitted (`closed -> open` and `closed -> pending` are strictly denied).

### Transition Matrix

| From State | To State | Allowed Roles | Denied Roles |
| :--- | :--- | :--- | :--- |
| `pending` | `open` | `recruiter` | `viewer`, `owner`, `agent`, `requester` |
| `open` | `closed` | `recruiter` | `viewer`, `owner`, `agent`, `requester` |
| `pending` | `closed` | `recruiter`, `owner`, `requester` | `viewer`, `agent` |
| `closed` | `pending` / `open` | *(None — Terminal)* | All roles |

### Actor Roles
- **Candidate-Side (`role`):**
  - `owner` (10 records) & `requester` (6 records): Can submit and directly withdraw/close `pending` applications.
  - `agent` (8 records): Can submit applications, but cannot withdraw (`pending -> closed` is denied).
- **Reviewer-Side (`reviewer_role`):**
  - `recruiter` (15 records): Full transition authority across `pending -> open`, `open -> closed`, and `pending -> closed`.
  - `viewer` (9 records): Strictly read-only inspection access; all state transitions are denied.

---

## 4. Assumptions & Limitations

1. **Synthetic Date Labels:** `input/data-dictionary.csv` defines `submitted_date` as an ISO date/time unit, whereas the supplied synthetic dataset uses placeholder labels (`Submitted Date 1` .. `Submitted Date 5`). `workflow_engine.py` preserves original values verbatim and flags this in `audit_note` without mutating source data.
2. **Strict Schema Validation:** Missing, null, empty, non-string, or unexpected extra fields are rejected rather than silently defaulted or coerced.
3. **Actor Assignment Check:** Only the `role` or `reviewer_role` assigned to a given `application_id` record can initiate transitions on that record.

---

## 5. How to Run

From inside the `SWYNEX-Design-candidate-workflow/` directory:

```bash
python3 src/workflow_engine.py
```

This validates all 24 records across `input/practice-data.csv` and `input/mock-input.json`, writes enriched outputs to `output/processed-workflow.csv` and `output/processed-workflow.json`, executes validation tests `T01`–`T05`, and writes `output/validation-results.csv` and `evidence/validation-evidence.txt`.
