import os
import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.db import connection

DEMO_ROWS = {
    "lahore": {
        "case_number": "PT-LHR-DEMO-001",
        "title": "Fictional archive inventory discrepancy",
        "category": "Property",
        "priority": "medium",
        "summary": "Fictional classroom scenario involving a discrepancy in a community archive inventory.",
        "person": ("Areeba Noor", "witness", "Fictional witness record for classroom use."),
        "evidence": ("Archive inventory sheet", "Document", "PT-LHR-EVD-001"),
    },
    "karachi": {
        "case_number": "PT-KHI-DEMO-001",
        "title": "Fictional equipment delivery mismatch",
        "category": "General",
        "priority": "high",
        "summary": "Fictional classroom scenario comparing a delivery manifest with a warehouse receipt.",
        "person": ("Hamza Iqbal", "other", "Fictional warehouse contact for classroom use."),
        "evidence": ("Delivery manifest copy", "Document", "PT-KHI-EVD-001"),
    },
    "islamabad": {
        "case_number": "PT-ISB-DEMO-001",
        "title": "Fictional digital records review",
        "category": "Cyber",
        "priority": "low",
        "summary": "Fictional classroom scenario reviewing inconsistencies in a mock digital activity log.",
        "person": ("Mira Shah", "witness", "Fictional systems contact for classroom use."),
        "evidence": ("Mock activity log", "Digital", "PT-ISB-EVD-001"),
    },
}


def stable_id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, "https://paktrace.invalid/demo/" + value))


def seed() -> None:
    if os.getenv("PAKTRACE_SEED_DEMO") != "YES":
        raise SystemExit("Set PAKTRACE_SEED_DEMO=YES to confirm fictional demo seeding.")
    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@paktrace.local").strip().lower()
    for city, item in DEMO_ROWS.items():
        case_id = stable_id(city + "/case")
        person_id = stable_id(city + "/person")
        evidence_id = stable_id(city + "/evidence")
        with connection(city) as conn:
            admin = conn.execute(
                "select id, name from app_users where lower(email)=lower(%s) and active=true",
                (admin_email,),
            ).fetchone()
            if not admin:
                raise RuntimeError(f"No active bootstrap administrator exists on {city}. Run migrations/bootstrap first.")
            case = conn.execute(
                """
                insert into cases(id, case_number, title, city, category, priority, summary, created_by)
                values(%s,%s,%s,%s,%s,%s,%s,%s)
                on conflict(case_number) do update
                set title=excluded.title, category=excluded.category,
                    priority=excluded.priority, summary=excluded.summary
                returning id
                """,
                (case_id, item["case_number"], item["title"], city, item["category"], item["priority"], item["summary"], admin["id"]),
            ).fetchone()
            case_id = case["id"]
            conn.execute(
                """
                insert into case_registry(case_id,case_number,owner_city,registered_by)
                values(%s,%s,%s,%s)
                on conflict(case_id) do update
                set case_number=excluded.case_number, owner_city=excluded.owner_city,
                    registered_by=excluded.registered_by
                """,
                (case_id, item["case_number"], city, admin["id"]),
            )
            person_name, relationship, person_details = item["person"]
            conn.execute(
                """
                insert into case_people(id, case_id, full_name, relationship, details, created_by)
                values(%s,%s,%s,%s,%s,%s)
                on conflict(id) do update
                set full_name=excluded.full_name, relationship=excluded.relationship, details=excluded.details
                """,
                (person_id, case_id, person_name, relationship, person_details, admin["id"]),
            )
            evidence_title, evidence_type, reference_code = item["evidence"]
            evidence = conn.execute(
                """
                insert into evidence(id, case_id, title, evidence_type, reference_code, description, created_by)
                values(%s,%s,%s,%s,%s,%s,%s)
                on conflict(reference_code) do update
                set title=excluded.title, evidence_type=excluded.evidence_type, description=excluded.description
                returning id
                """,
                (evidence_id, case_id, evidence_title, evidence_type, reference_code, "Fictional demonstration item. Not real evidence.", admin["id"]),
            ).fetchone()
            conn.execute(
                """
                insert into evidence_custody_events(evidence_id, to_handler, action, notes, actor_id)
                select %s, %s, 'registered', 'Initial fictional demo registration', %s
                where not exists (
                    select 1 from evidence_custody_events where evidence_id=%s
                )
                """,
                (evidence["id"], admin["name"], admin["id"], evidence["id"]),
            )
        print(f"{city}: fictional demo case ready")


if __name__ == "__main__":
    seed()
