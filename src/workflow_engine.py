"""
SWYNEX Full Stack Developer Internship - Task 01: Design Candidate Workflow
Module: workflow_engine.py
Author: Tariq Jameel
"""

import csv
import json
import os
import re
from datetime import datetime, timezone

REQUIRED_FIELDS = ["application_id", "role", "status", "submitted_date", "reviewer_role"]
VALID_CANDIDATE_ROLES = {"owner", "agent", "requester"}
VALID_REVIEWER_ROLES = {"recruiter", "viewer"}
VALID_STATUSES = {"pending", "open", "closed"}
TERMINAL_STATUSES = {"closed"}
APPLICATION_ID_PATTERN = re.compile(r"^APPLICATION-[0-9]{4}$")

TRANSITION_PERMISSIONS = {
    ("pending", "open"): {"recruiter"},
    ("open", "closed"): {"recruiter"},
    ("pending", "closed"): {"recruiter", "owner", "requester"},
}


def validate_record(record: dict) -> tuple[bool, list[str]]:
    """Validates a record strictly without silently replacing missing values."""
    errors = []
    if not isinstance(record, dict) or len(record) == 0:
        return False, ["Record is empty or not a valid dictionary object."]

    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append(f"Missing required field: '{field}'")
        else:
            val = record[field]
            if val is None or (isinstance(val, str) and val.strip() == "") or (not isinstance(val, str) and str(val).strip() == ""):
                errors.append(f"Empty or null value in required field: '{field}'")
            elif not isinstance(val, str):
                errors.append(f"Invalid type for field '{field}': expected string.")

    extra_fields = [k for k in record.keys() if k not in REQUIRED_FIELDS]
    if extra_fields:
        errors.append(f"Unexpected additional field(s): {extra_fields}")

    if errors:
        return False, errors

    app_id = str(record["application_id"]).strip()
    role = str(record["role"]).strip()
    status = str(record["status"]).strip()
    reviewer_role = str(record["reviewer_role"]).strip()

    if not APPLICATION_ID_PATTERN.match(app_id):
        errors.append(f"Invalid application_id format '{app_id}' (expected APPLICATION-XXXX).")
    if role not in VALID_CANDIDATE_ROLES:
        errors.append(f"Invalid candidate role '{role}'. Allowed: {sorted(VALID_CANDIDATE_ROLES)}.")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid status '{status}'. Allowed: {sorted(VALID_STATUSES)}.")
    if reviewer_role not in VALID_REVIEWER_ROLES:
        errors.append(f"Invalid reviewer_role '{reviewer_role}'. Allowed: {sorted(VALID_REVIEWER_ROLES)}.")

    return len(errors) == 0, errors


def evaluate_transition(record: dict, actor_role: str, target_status: str) -> tuple[bool, str]:
    """Evaluates whether actor_role can transition record to target_status."""
    is_valid, errors = validate_record(record)
    if not is_valid:
        return False, f"REJECTED (Schema/Input Error): {'; '.join(errors)}"

    if not isinstance(actor_role, str) or not actor_role.strip():
        return False, "REJECTED (Invalid Actor Role): Actor role must be a non-empty string."
    if not isinstance(target_status, str) or not target_status.strip():
        return False, "REJECTED (Invalid Target State): Target status must be a non-empty string."

    current_status = record["status"].strip()
    actor = actor_role.strip()
    target = target_status.strip()

    if target not in VALID_STATUSES:
        return False, f"REJECTED (Invalid Target State): '{target}' is not a valid state."

    record_actors = {record["role"].strip(), record["reviewer_role"].strip()}
    if actor not in record_actors:
        return False, f"DENIED (Actor Mismatch): Actor '{actor}' is not assigned to {record['application_id']}."

    if current_status == target:
        return False, f"DENIED (No-Op Transition): Application is already in '{current_status}' state."

    if current_status in TERMINAL_STATUSES:
        return False, f"DENIED (Terminal State Constraint): Cannot transition out of '{current_status}' state."

    transition_key = (current_status, target)
    if transition_key not in TRANSITION_PERMISSIONS:
        return False, f"DENIED (Invalid Transition Path): '{current_status}' -> '{target}' is not allowed."

    allowed_actors = TRANSITION_PERMISSIONS[transition_key]
    if actor not in allowed_actors:
        return (
            False,
            f"DENIED (Permission Constraint): Role '{actor}' cannot transition "
            f"'{current_status}' -> '{target}'. Permitted roles: {sorted(allowed_actors)}.",
        )

    return (
        True,
        f"ALLOWED: Role '{actor}' transitioned {record['application_id']} "
        f"from '{current_status}' -> '{target}'.",
    )


def get_permitted_next_states(record: dict) -> dict:
    """Returns permitted next states for candidate-side and reviewer-side roles."""
    current_status = record["status"].strip()
    cand_role = record["role"].strip()
    rev_role = record["reviewer_role"].strip()

    cand_allowed, rev_allowed = [], []
    for (src, dst), allowed_roles in TRANSITION_PERMISSIONS.items():
        if src == current_status:
            if cand_role in allowed_roles:
                cand_allowed.append(dst)
            if rev_role in allowed_roles:
                rev_allowed.append(dst)

    return {
        "candidate_permitted_transitions": sorted(cand_allowed),
        "reviewer_permitted_transitions": sorted(rev_allowed),
    }


def process_practice_dataset(input_csv_path: str, input_json_path: str, output_csv_path: str, output_json_path: str) -> list[dict]:
    """Processes all 24 supplied records and generates enriched CSV/JSON outputs."""
    with open(input_csv_path, mode="r", encoding="utf-8", newline="") as f:
        csv_records = list(csv.DictReader(f))
    with open(input_json_path, mode="r", encoding="utf-8") as f:
        json_records = json.load(f)

    if len(csv_records) != len(json_records):
        raise ValueError("Input parity mismatch between CSV and JSON.")

    processed_records = []
    for idx, row in enumerate(csv_records):
        if row != json_records[idx]:
            raise ValueError(f"Record mismatch at index {idx}")
        is_valid, errors = validate_record(row)
        perms = get_permitted_next_states(row) if is_valid else {
            "candidate_permitted_transitions": [],
            "reviewer_permitted_transitions": [],
        }

        submitted_date_val = str(row.get("submitted_date") or "").strip()
        status_val = str(row.get("status") or "").strip()
        date_is_iso = is_valid and bool(re.match(r"^\d{4}-\d{2}-\d{2}", submitted_date_val))
        date_note = (
            "ISO-8601 compliant"
            if date_is_iso
            else "Synthetic placeholder label preserved (non-ISO unit per data-dictionary)"
        )

        processed_records.append({
            "application_id": row.get("application_id", ""),
            "role": row.get("role", ""),
            "status": row.get("status", ""),
            "submitted_date": row.get("submitted_date", ""),
            "reviewer_role": row.get("reviewer_role", ""),
            "schema_valid": "VALID" if is_valid else "INVALID",
            "candidate_allowed_next": "|".join(perms["candidate_permitted_transitions"]) or "NONE",
            "reviewer_allowed_next": "|".join(perms["reviewer_permitted_transitions"]) or "NONE",
            "is_terminal_state": "YES" if status_val in TERMINAL_STATUSES else "NO",
            "audit_note": date_note if is_valid else "; ".join(errors),
        })

    output_fieldnames = [
        "application_id",
        "role",
        "status",
        "submitted_date",
        "reviewer_role",
        "schema_valid",
        "candidate_allowed_next",
        "reviewer_allowed_next",
        "is_terminal_state",
        "audit_note",
    ]
    with open(output_csv_path, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames)
        writer.writeheader()
        writer.writerows(processed_records)

    with open(output_json_path, mode="w", encoding="utf-8") as f:
        json.dump(processed_records, f, indent=2)

    return processed_records


def run_validation_suite(records_by_id: dict, validation_output_csv: str) -> list[dict]:
    """Executes test cases T01-T05 and writes output/validation-results.csv."""
    test_results = []

    ok_t01, msg_t01 = evaluate_transition(records_by_id["APPLICATION-0001"], "recruiter", "open")
    test_results.append({
        "test_id": "T01",
        "test_case": "Normal input (recruiter transitions APPLICATION-0001 from pending to open)",
        "expected": "ALLOWED: recruiter transitions pending -> open",
        "observed": msg_t01,
        "pass_fail": "PASS" if ok_t01 else "FAIL",
        "evidence": "Executed workflow_engine.py against input/practice-data.csv [APPLICATION-0001]; see evidence/validation-evidence.txt",
    })

    synthetic_empty = {
        "application_id": "APPLICATION-9901",
        "role": "owner",
        "status": "",
        "submitted_date": "Submitted Date 1",
        "reviewer_role": "",
    }
    ok_t02, msg_t02 = evaluate_transition(synthetic_empty, "recruiter", "open")
    test_results.append({
        "test_id": "T02",
        "test_case": "Missing or empty input (synthetic record APPLICATION-9901 with empty status and reviewer_role)",
        "expected": "REJECTED with missing-field validation errors without silently replacing empty values",
        "observed": msg_t02,
        "pass_fail": "PASS" if (not ok_t02 and "Empty or null value" in msg_t02) else "FAIL",
        "evidence": "Executed synthetic missing-value case APPLICATION-9901 in workflow_engine.py; see evidence/validation-evidence.txt",
    })

    ok_t03, msg_t03 = evaluate_transition(records_by_id["APPLICATION-0002"], "viewer", "open")
    test_results.append({
        "test_id": "T03",
        "test_case": "Constraint violation - Role permission (viewer attempts pending -> open on APPLICATION-0002)",
        "expected": "DENIED (Permission Constraint): viewer is read-only and cannot change state",
        "observed": msg_t03,
        "pass_fail": "PASS" if (not ok_t03 and "Permission Constraint" in msg_t03) else "FAIL",
        "evidence": "Executed workflow_engine.py against input/practice-data.csv [APPLICATION-0002]; see evidence/validation-evidence.txt",
    })

    ok_t04, msg_t04 = evaluate_transition(records_by_id["APPLICATION-0004"], "recruiter", "open")
    test_results.append({
        "test_id": "T04",
        "test_case": "Constraint violation - Terminal state (recruiter attempts closed -> open on APPLICATION-0004)",
        "expected": "DENIED (Terminal State Constraint): closed applications cannot be reopened",
        "observed": msg_t04,
        "pass_fail": "PASS" if (not ok_t04 and "Terminal State Constraint" in msg_t04) else "FAIL",
        "evidence": "Executed workflow_engine.py against input/practice-data.csv [APPLICATION-0004]; see evidence/validation-evidence.txt",
    })

    ok_t05a, msg_t05a = evaluate_transition(records_by_id["APPLICATION-0003"], "owner", "closed")
    ok_t05b, msg_t05b = evaluate_transition(records_by_id["APPLICATION-0008"], "agent", "closed")
    test_results.append({
        "test_id": "T05",
        "test_case": "Candidate withdrawal permission boundary (owner allowed pending -> closed; agent denied)",
        "expected": "Owner ALLOWED to withdraw pending application; Agent DENIED permission",
        "observed": f"[Owner]: {msg_t05a} | [Agent]: {msg_t05b}",
        "pass_fail": "PASS" if (ok_t05a and not ok_t05b) else "FAIL",
        "evidence": "Executed workflow_engine.py on APPLICATION-0003 & APPLICATION-0008; see evidence/validation-evidence.txt",
    })

    fieldnames = ["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"]
    with open(validation_output_csv, mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(test_results)

    return test_results


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    input_csv = os.path.join(root, "input", "practice-data.csv")
    input_json = os.path.join(root, "input", "mock-input.json")
    output_csv = os.path.join(root, "output", "processed-workflow.csv")
    output_json = os.path.join(root, "output", "processed-workflow.json")
    val_csv = os.path.join(root, "output", "validation-results.csv")
    ev_txt = os.path.join(root, "evidence", "validation-evidence.txt")

    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    os.makedirs(os.path.dirname(ev_txt), exist_ok=True)

    lines = []
    def log(text=""):
        print(text)
        lines.append(text)

    log("=" * 78)
    log("SWYNEX RECRUITMENT PORTAL - CANDIDATE WORKFLOW ENGINE (EXECUTION LOG)")
    log(f"Timestamp (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    log("=" * 78)

    processed = process_practice_dataset(input_csv, input_json, output_csv, output_json)
    valid_count = sum(1 for r in processed if r["schema_valid"] == "VALID")
    log(f"\n[1] Batch Dataset Processing Complete: {valid_count}/{len(processed)} records validated.")
    log("    -> Saved CSV output : output/processed-workflow.csv")
    log("    -> Saved JSON output: output/processed-workflow.json")

    status_counts = {}
    for r in processed:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
    log(f"    -> Status Distribution: {status_counts}")

    with open(input_csv, mode="r", encoding="utf-8", newline="") as f:
        raw_records = {row["application_id"]: row for row in csv.DictReader(f)}

    results = run_validation_suite(raw_records, val_csv)
    log(f"\n[2] Validation Suite Complete ({len(results)} test cases executed):")
    log("-" * 78)
    for res in results:
        log(f"[{res['pass_fail']}] {res['test_id']}: {res['test_case']}")
        log(f"       Expected: {res['expected']}")
        log(f"       Observed: {res['observed']}")
        log("-" * 78)

    log("    -> Saved Validation Table: output/validation-results.csv")
    log("=" * 78)

    with open(ev_txt, mode="w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
