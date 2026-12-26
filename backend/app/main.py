from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr, field_validator
from .config import settings
from .db import CITIES, connection, prepared_transaction_command
from .security import current_user, require_roles, verify_password, issue_token, hash_password

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=True, allow_methods=["GET","POST","PATCH"], allow_headers=["Authorization","Content-Type"])

class Login(BaseModel):
    email: EmailStr
    password: str

class CaseCreate(BaseModel):
    title: str = Field(min_length=4, max_length=180)
    case_number: str = Field(min_length=3, max_length=40)
    city: str
    category: str = "General"
    priority: str = "medium"
    summary: str = Field(default="", max_length=4000)

class PersonCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    relationship: str = Field(pattern="^(suspect|witness|victim|other)$")
    phone: str = Field(default="", max_length=40)
    details: str = Field(default="", max_length=2000)

class EvidenceCreate(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    evidence_type: str = Field(min_length=2, max_length=80)
    reference_code: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=3000)

class NoteCreate(BaseModel):
    body: str = Field(min_length=2, max_length=4000)

class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=14, max_length=72)
    role: str = Field(pattern="^(investigator|reviewer)$")
    city: str

    @field_validator("password")
    @classmethod
    def validate_bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 UTF-8 bytes")
        return value


class AssignmentCreate(BaseModel):
    assignee_email: EmailStr
    notes: str = Field(default="", max_length=2000)


class UserStatus(BaseModel):
    active: bool


class CustodyTransfer(BaseModel):
    to_handler: str = Field(min_length=2, max_length=160)
    notes: str = Field(default="", max_length=2000)

def log_event(conn, actor, action, entity_type, entity_id, detail=""):
    conn.execute("insert into audit_events(actor_id, actor_name, action, entity_type, entity_id, detail) values (%s,%s,%s,%s,%s,%s)",
        (actor["id"], actor["name"], action, entity_type, str(entity_id), detail))

@app.get("/api/health")
def health():
    nodes = []
    for city in CITIES:
        try:
            with connection(city) as conn:
                row = conn.execute(
                    "select current_database() as database, current_setting('server_version') as version, now() as checked_at"
                ).fetchone()
                nodes.append({
                    "city": city,
                    "status": "online",
                    "database": row["database"],
                    "version": row["version"],
                    "checked_at": row["checked_at"].isoformat(),
                })
        except Exception as exc:
            nodes.append({
                "city": city,
                "status": "offline",
                "error": type(exc).__name__,
            })
    return {
        "status": "online" if all(n["status"] == "online" for n in nodes) else "degraded",
        "nodes": nodes,
    }


@app.post("/api/auth/login")
def login(data: Login):
    unavailable = []
    for city in CITIES:
        try:
            with connection(city) as conn:
                user = conn.execute(
                    "select id,name,email,role,active,password_hash from app_users where lower(email)=lower(%s)",
                    (data.email,),
                ).fetchone()
        except Exception:
            unavailable.append(city)
            continue
        if user and user["active"] and verify_password(data.password, user["password_hash"]):
            public_user = {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"],
                "city": city,
            }
            return {
                "access_token": issue_token(user, city),
                "token_type": "bearer",
                "user": public_user,
            }
    if len(unavailable) == len(CITIES):
        raise HTTPException(503, "All account nodes are temporarily unavailable.")
    if unavailable:
        raise HTTPException(503, {
            "message": "Account verification is incomplete because a city node is unavailable.",
            "available_nodes": [city for city in CITIES if city not in unavailable],
        })
    raise HTTPException(401, "Email or password is incorrect")


@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return user

@app.get("/api/users")
def list_users(user=Depends(require_roles("admin"))):
    items = []
    unavailable = []
    for node in CITIES:
        try:
            with connection(node) as conn:
                rows = conn.execute(
                    "select id, name, email, role, active, created_at from app_users order by created_at"
                ).fetchall()
                items.extend([
                    {**row, "city": node, "created_at": row["created_at"].isoformat()}
                    for row in rows
                ])
        except Exception:
            unavailable.append(node)
    return {"items": items, "complete": not unavailable, "unavailable_nodes": unavailable}


@app.post("/api/users", status_code=201)
def create_user(data: UserCreate, user=Depends(require_roles("admin"))):
    if data.city not in CITIES:
        raise HTTPException(400, "Select a valid city node")
    email = str(data.email).lower()
    unavailable = []
    for node in CITIES:
        try:
            with connection(node) as conn:
                exists = conn.execute(
                    "select 1 from app_users where lower(email)=lower(%s)",
                    (email,),
                ).fetchone()
                if exists:
                    raise HTTPException(409, "An account with this email already exists")
        except HTTPException:
            raise
        except Exception:
            unavailable.append(node)
    if unavailable:
        raise HTTPException(503, {"message": "Account uniqueness could not be verified across every city node.", "unavailable_nodes": unavailable})
    with connection(data.city) as conn:
        row = conn.execute(
            """
            insert into app_users(name,email,password_hash,role)
            values(%s,%s,%s,%s)
            returning id,name,email,role,active,created_at
            """,
            (data.name.strip(), email, hash_password(data.password), data.role),
        ).fetchone()
        log_event(conn, user, "user.created", "user", row["id"], f"{email}; role={data.role}; city={data.city}")
    return {**row, "city": data.city, "created_at": row["created_at"].isoformat()}


@app.patch("/api/users/{user_id}/status")
def update_user_status(user_id: int, city: str, data: UserStatus, user=Depends(require_roles("admin"))):
    if city not in CITIES:
        raise HTTPException(400, "Unknown city")
    if city == user["city"] and user_id == user["id"] and not data.active:
        raise HTTPException(409, "You cannot deactivate your own active session")
    with connection(city) as conn:
        row = conn.execute(
            "update app_users set active=%s where id=%s returning id,name,email,role,active",
            (data.active, user_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "User not found")
        log_event(conn, user, "user.status_changed", "user", user_id, f"active={data.active}; city={city}")
    return {**row, "city": city}


@app.get("/api/dashboard")
def dashboard(user=Depends(current_user)):
    totals = {"cases": 0, "open": 0, "evidence": 0, "people": 0}
    recent = []
    unavailable = []
    for city in CITIES:
        try:
            with connection(city) as conn:
                cases = conn.execute(
                    "select count(*) as total, count(*) filter (where status not in ('closed','archived')) as open from cases"
                ).fetchone()
                totals["cases"] += cases["total"]
                totals["open"] += cases["open"]
                totals["evidence"] += conn.execute("select count(*) as n from evidence").fetchone()["n"]
                totals["people"] += conn.execute("select count(*) as n from case_people").fetchone()["n"]
                recent.extend([
                    {**row, "city": city}
                    for row in conn.execute(
                        "select id,case_number,title,status,priority,created_at from cases order by created_at desc limit 5"
                    ).fetchall()
                ])
        except Exception:
            unavailable.append(city)
    recent.sort(key=lambda row: row["created_at"], reverse=True)
    return {
        "totals": totals,
        "recent": [{**row, "created_at": row["created_at"].isoformat()} for row in recent[:8]],
        "user": user["name"],
        "complete": not unavailable,
        "unavailable_nodes": unavailable,
    }


@app.get("/api/cases")
def list_cases(
    city: str | None = None,
    q: str = Query("", max_length=100),
    status: str | None = None,
    limit: int = Query(100, ge=1, le=300),
    user=Depends(current_user),
):
    if city and city not in CITIES:
        raise HTTPException(400, "Unknown city")
    selected = [city] if city else list(CITIES)
    rows = []
    unavailable = []
    for node in selected:
        try:
            with connection(node) as conn:
                rows += [
                    {**row, "city": node, "created_at": row["created_at"].isoformat()}
                    for row in conn.execute(
                        """
                        select id,case_number,title,status,priority,category,created_at
                        from cases
                        where (%s='' or title ilike %s or case_number ilike %s)
                          and (%s is null or status=%s)
                        order by created_at desc limit %s
                        """,
                        (q, f"%{q}%", f"%{q}%", status, status, limit),
                    ).fetchall()
                ]
        except Exception:
            unavailable.append(node)
    rows.sort(key=lambda row: row["created_at"], reverse=True)
    return {"items": rows[:limit], "complete": not unavailable, "unavailable_nodes": unavailable}


@app.post("/api/cases",status_code=201)
def create_case(data:CaseCreate,user=Depends(require_roles("admin","investigator"))):
    if data.city not in CITIES: raise HTTPException(400,"Select a valid city")
    cid=str(uuid4())
    with connection(data.city) as conn:
        row=conn.execute("""insert into cases(id,case_number,title,city,category,priority,summary,created_by) values(%s,%s,%s,%s,%s,%s,%s,%s) returning id,case_number,title,status,priority,category,created_at""",
            (cid,data.case_number,data.title,data.city,data.category,data.priority,data.summary,user["id"])).fetchone()
        conn.execute(
            "insert into case_registry(case_id,case_number,owner_city,registered_by) values(%s,%s,%s,%s)",
            (cid, data.case_number, data.city, user["id"]),
        )
        log_event(conn,user,"case.created","case",cid,data.case_number)
    return {**row,"city":data.city,"created_at":row["created_at"].isoformat()}

@app.get("/api/cases/{case_id}")
def case_detail(case_id:str,city:str,user=Depends(current_user)):
    if city not in CITIES: raise HTTPException(400,"City is required")
    with connection(city) as conn:
        case=conn.execute("select * from cases where id=%s",(case_id,)).fetchone()
        if not case: raise HTTPException(404,"Case not found on selected city node")
        people=conn.execute("select * from case_people where case_id=%s order by created_at",(case_id,)).fetchall()
        evidence=conn.execute("select * from evidence where case_id=%s order by created_at desc",(case_id,)).fetchall()
        assignments=conn.execute("select * from case_assignments where case_id=%s order by created_at desc",(case_id,)).fetchall()
        custody=conn.execute(
            """
            select h.id, h.evidence_id, e.reference_code, h.from_handler, h.to_handler,
                   h.action, h.notes, h.created_at
            from evidence_custody_events h
            join evidence e on e.id=h.evidence_id
            where e.case_id=%s
            order by h.created_at desc, h.id desc
            """,
            (case_id,),
        ).fetchall()
        notes=conn.execute("select * from case_notes where case_id=%s order by created_at desc",(case_id,)).fetchall()
        events=conn.execute("select * from audit_events where entity_id=%s order by created_at desc limit 30",(case_id,)).fetchall()
    def clean(rows): return [{k:(v.isoformat() if hasattr(v,"isoformat") else v) for k,v in r.items()} for r in rows]
    return {"case":clean([case])[0],"people":clean(people),"evidence":clean(evidence),"assignments":clean(assignments),"custody":clean(custody),"notes":clean(notes),"events":clean(events)}

@app.patch("/api/cases/{case_id}/status")
def update_status(case_id:str,city:str,status:str,user=Depends(require_roles("admin","investigator"))):
    if city not in CITIES or status not in ("open","investigating","pending","closed","archived"): raise HTTPException(400,"Invalid city or status")
    with connection(city) as conn:
        row=conn.execute("update cases set status=%s,updated_at=now() where id=%s returning id",(status,case_id)).fetchone()
        if not row: raise HTTPException(404,"Case not found")
        log_event(conn,user,"case.status_changed","case",case_id,status)
    return {"success":True,"status":status}

@app.post("/api/cases/{case_id}/people",status_code=201)
def add_person(case_id:str,city:str,data:PersonCreate,user=Depends(require_roles("admin","investigator"))):
    if city not in CITIES: raise HTTPException(400,"Invalid city")
    pid=str(uuid4())
    with connection(city) as conn:
        if not conn.execute("select id from cases where id=%s",(case_id,)).fetchone(): raise HTTPException(404,"Case not found")
        row=conn.execute("insert into case_people(id,case_id,full_name,relationship,phone,details,created_by) values(%s,%s,%s,%s,%s,%s,%s) returning *",(pid,case_id,data.full_name,data.relationship,data.phone,data.details,user["id"])).fetchone()
        log_event(conn,user,"person.added","case",case_id,data.full_name)
    return {**row,"created_at":row["created_at"].isoformat()}

@app.post("/api/cases/{case_id}/evidence",status_code=201)
def add_evidence(case_id:str,city:str,data:EvidenceCreate,user=Depends(require_roles("admin","investigator"))):
    if city not in CITIES: raise HTTPException(400,"Invalid city")
    eid=str(uuid4())
    with connection(city) as conn:
        if not conn.execute("select id from cases where id=%s",(case_id,)).fetchone(): raise HTTPException(404,"Case not found")
        row=conn.execute("insert into evidence(id,case_id,title,evidence_type,reference_code,description,created_by) values(%s,%s,%s,%s,%s,%s,%s) returning *",(eid,case_id,data.title,data.evidence_type,data.reference_code,data.description,user["id"])).fetchone()
        conn.execute("insert into evidence_custody_events(evidence_id,to_handler,action,notes,actor_id) values(%s,%s,'registered','Initial evidence registration',%s)",(eid,user["name"],user["id"]))
        log_event(conn,user,"evidence.registered","case",case_id,data.reference_code)
    return {**row,"created_at":row["created_at"].isoformat()}

@app.get("/api/people")
def list_people(city: str | None = None, q: str = "", limit: int = Query(100, ge=1, le=200), user=Depends(current_user)):
    if city and city not in CITIES:
        raise HTTPException(400, "Unknown city")
    selected = [city] if city else list(CITIES)
    items = []
    unavailable = []
    for node in selected:
        try:
            with connection(node) as conn:
                rows = conn.execute(
                    """
                    select p.id, p.case_id, p.full_name, p.relationship, p.phone,
                           p.details, p.created_at, c.case_number, c.title as case_title
                    from case_people p
                    join cases c on c.id=p.case_id
                    where (%s='' or p.full_name ilike %s or c.case_number ilike %s
                           or p.relationship ilike %s)
                    order by p.created_at desc limit %s
                    """,
                    (q, f"%{q}%", f"%{q}%", f"%{q}%", limit),
                ).fetchall()
                items.extend([{**row, "city": node, "created_at": row["created_at"].isoformat()} for row in rows])
        except Exception:
            unavailable.append(node)
    items.sort(key=lambda row: row["created_at"], reverse=True)
    return {"items": items[:limit], "complete": not unavailable, "unavailable_nodes": unavailable}


@app.get("/api/evidence")
def list_evidence(city: str | None = None, q: str = "", limit: int = Query(100, ge=1, le=200), user=Depends(current_user)):
    if city and city not in CITIES:
        raise HTTPException(400, "Unknown city")
    selected = [city] if city else list(CITIES)
    items = []
    unavailable = []
    for node in selected:
        try:
            with connection(node) as conn:
                rows = conn.execute(
                    """
                    select e.id, e.case_id, e.title, e.evidence_type, e.reference_code,
                           e.description, e.created_at, c.case_number, c.title as case_title,
                           latest.to_handler as current_handler, latest.created_at as custody_updated_at
                    from evidence e
                    join cases c on c.id=e.case_id
                    left join lateral (
                        select to_handler, created_at
                        from evidence_custody_events
                        where evidence_id=e.id
                        order by created_at desc, id desc limit 1
                    ) latest on true
                    where (%s='' or e.title ilike %s or e.reference_code ilike %s
                           or e.evidence_type ilike %s or c.case_number ilike %s)
                    order by e.created_at desc limit %s
                    """,
                    (q, f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%", limit),
                ).fetchall()
                items.extend([
                    {
                        **row,
                        "city": node,
                        "created_at": row["created_at"].isoformat(),
                        "custody_updated_at": row["custody_updated_at"].isoformat() if row["custody_updated_at"] else None,
                    }
                    for row in rows
                ])
        except Exception:
            unavailable.append(node)
    items.sort(key=lambda row: row["created_at"], reverse=True)
    return {"items": items[:limit], "complete": not unavailable, "unavailable_nodes": unavailable}


@app.post("/api/evidence/{evidence_id}/custody", status_code=201)
def transfer_custody(evidence_id: str, city: str, data: CustodyTransfer, user=Depends(require_roles("admin", "investigator"))):
    if city not in CITIES:
        raise HTTPException(400, "Unknown city")
    with connection(city) as conn:
        evidence = conn.execute(
            "select id, case_id, reference_code from evidence where id=%s for update",
            (evidence_id,),
        ).fetchone()
        if not evidence:
            raise HTTPException(404, "Evidence record not found")
        latest = conn.execute(
            """
            select to_handler from evidence_custody_events
            where evidence_id=%s order by created_at desc, id desc limit 1
            """,
            (evidence_id,),
        ).fetchone()
        if not latest:
            raise HTTPException(409, "Custody history is missing; reconcile this record before transfer")
        current_handler = latest["to_handler"]
        if current_handler.casefold() == data.to_handler.strip().casefold():
            raise HTTPException(409, "Evidence is already assigned to this handler")
        event = conn.execute(
            """
            insert into evidence_custody_events
                (evidence_id, from_handler, to_handler, action, notes, actor_id)
            values (%s, %s, %s, 'transferred', %s, %s)
            returning id, evidence_id, from_handler, to_handler, action, notes, created_at
            """,
            (evidence_id, current_handler, data.to_handler.strip(), data.notes, user["id"]),
        ).fetchone()
        log_event(conn, user, "evidence.custody_transferred", "evidence", evidence_id, evidence["reference_code"])
    return {**event, "created_at": event["created_at"].isoformat(), "city": city}


@app.post("/api/cases/{case_id}/assignments", status_code=201)
def assign_case(case_id: str, city: str, data: AssignmentCreate, user=Depends(require_roles("admin", "investigator"))):
    if city not in CITIES:
        raise HTTPException(400, "Invalid city")
    assignee_email = str(data.assignee_email).lower()
    unavailable = []
    assignee = None
    for node in CITIES:
        try:
            with connection(node) as conn:
                row = conn.execute("select name,email,role from app_users where lower(email)=lower(%s) and active=true", (assignee_email,)).fetchone()
                if row:
                    if row["role"] != "investigator":
                        raise HTTPException(400, "Cases can only be assigned to active investigators")
                    assignee = row
        except HTTPException:
            raise
        except Exception:
            unavailable.append(node)
    if unavailable:
        raise HTTPException(503, {"message": "Investigator account lookup is incomplete.", "unavailable_nodes": unavailable})
    if not assignee:
        raise HTTPException(404, "No active investigator account was found for this email")
    with connection(city) as conn:
        if not conn.execute("select id from cases where id=%s", (case_id,)).fetchone():
            raise HTTPException(404, "Case not found")
        row = conn.execute(
            """
            insert into case_assignments
                (id,case_id,assignee_name,assignee_email,assigned_by_name,assigned_by_email,notes)
            values(%s,%s,%s,%s,%s,%s,%s)
            returning *
            """,
            (str(uuid4()), case_id, assignee["name"], assignee_email, user["name"], user["email"], data.notes),
        ).fetchone()
        log_event(conn, user, "case.assigned", "case", case_id, assignee_email)
    return {**row, "created_at": row["created_at"].isoformat(), "city": city}


@app.patch("/api/assignments/{assignment_id}/status")
def update_assignment_status(assignment_id: str, city: str, status: str, user=Depends(require_roles("admin", "investigator"))):
    if city not in CITIES or status not in ("active", "completed"):
        raise HTTPException(400, "Invalid city or assignment status")
    with connection(city) as conn:
        row = conn.execute(
            """
            update case_assignments
            set status=%s, completed_at=case when %s='completed' then now() else null end
            where id=%s returning id,case_id,assignee_name,assignee_email,status,completed_at
            """,
            (status, status, assignment_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Assignment not found")
        log_event(conn, user, "case.assignment_status_changed", "case", row["case_id"], f"{row['assignee_email']}; {status}")
    return {**row, "completed_at": row["completed_at"].isoformat() if row["completed_at"] else None, "city": city}

@app.post("/api/cases/{case_id}/notes",status_code=201)
def add_note(case_id:str,city:str,data:NoteCreate,user=Depends(require_roles("admin","investigator"))):
    if city not in CITIES: raise HTTPException(400,"Invalid city")
    nid=str(uuid4())
    with connection(city) as conn:
        if not conn.execute("select id from cases where id=%s",(case_id,)).fetchone(): raise HTTPException(404,"Case not found")
        row=conn.execute("insert into case_notes(id,case_id,body,author_id,author_name) values(%s,%s,%s,%s,%s) returning *",(nid,case_id,data.body,user["id"],user["name"])).fetchone()
        log_event(conn,user,"note.added","case",case_id,"Investigation note added")
    return {**row,"created_at":row["created_at"].isoformat()}

@app.get("/api/audit")
def audit(
    city: str | None = None,
    limit: int = Query(100, ge=1, le=300),
    user=Depends(current_user),
):
    if city and city not in CITIES:
        raise HTTPException(400, "Unknown city")
    nodes = [city] if city else list(CITIES)
    rows = []
    unavailable = []
    for node in nodes:
        try:
            with connection(node) as conn:
                rows += [
                    {**row, "city": node, "created_at": row["created_at"].isoformat()}
                    for row in conn.execute(
                        "select id,actor_name,action,entity_type,entity_id,detail,created_at from audit_events order by created_at desc limit %s",
                        (limit,),
                    ).fetchall()
                ]
        except Exception:
            unavailable.append(node)
    rows.sort(key=lambda row: row["created_at"], reverse=True)
    return {"items": rows[:limit], "complete": not unavailable, "unavailable_nodes": unavailable}


@app.get("/api/database/fragmentation")
def fragmentation(user=Depends(current_user)):
    result = []
    unavailable = []
    for city in CITIES:
        try:
            with connection(city) as conn:
                counts = {
                    table: conn.execute(f"select count(*) as n from {table}").fetchone()["n"]
                    for table in ("cases", "case_people", "evidence")
                }
                result.append({"city": city, "status": "online", "counts": counts})
        except Exception as exc:
            unavailable.append(city)
            result.append({"city": city, "status": "unavailable", "error": type(exc).__name__})
    return {"nodes": result, "complete": not unavailable, "unavailable_nodes": unavailable}


@app.get("/api/database/fragmentation/verify")
def verify_fragmentation(user=Depends(current_user)):
    node_rows = []
    case_owners = {}
    registry_owners = {}
    misplaced = []
    misplaced_registry = []
    orphan_counts = {}
    unavailable = []
    observed_total = 0
    registry_total = 0

    for node in CITIES:
        try:
            with connection(node) as conn:
                cases = conn.execute("select id::text as id, city from cases").fetchall()
                registry = conn.execute(
                    "select case_id::text as case_id, owner_city from case_registry"
                ).fetchall()
                counts = {
                    table: conn.execute(f"select count(*) as n from {table}").fetchone()["n"]
                    for table in ("cases", "case_people", "evidence", "case_assignments", "case_registry")
                }
                orphan_counts[node] = {
                    "people_without_case": conn.execute(
                        "select count(*) as n from case_people p left join cases c on c.id=p.case_id where c.id is null"
                    ).fetchone()["n"],
                    "evidence_without_case": conn.execute(
                        "select count(*) as n from evidence e left join cases c on c.id=e.case_id where c.id is null"
                    ).fetchone()["n"],
                    "notes_without_case": conn.execute(
                        "select count(*) as n from case_notes n left join cases c on c.id=n.case_id where c.id is null"
                    ).fetchone()["n"],
                    "assignments_without_case": conn.execute(
                        "select count(*) as n from case_assignments a left join cases c on c.id=a.case_id where c.id is null"
                    ).fetchone()["n"],
                    "custody_without_evidence": conn.execute(
                        "select count(*) as n from evidence_custody_events h left join evidence e on e.id=h.evidence_id where e.id is null"
                    ).fetchone()["n"],
                }
                for row in cases:
                    case_owners.setdefault(row["id"], []).append(node)
                    observed_total += 1
                    if row["city"] != node:
                        misplaced.append({"case_id": row["id"], "stored_city": row["city"], "actual_node": node})
                for row in registry:
                    registry_owners.setdefault(row["case_id"], []).append(node)
                    registry_total += 1
                    if row["owner_city"] != node:
                        misplaced_registry.append({
                            "case_id": row["case_id"],
                            "registered_owner": row["owner_city"],
                            "actual_registry_node": node,
                        })
                node_rows.append({"city": node, "status": "online", "counts": counts})
        except Exception as exc:
            unavailable.append(node)
            node_rows.append({"city": node, "status": "unavailable", "error": type(exc).__name__})

    duplicates = [
        {"case_id": case_id, "nodes": nodes}
        for case_id, nodes in case_owners.items()
        if len(nodes) > 1
    ]
    duplicate_registry = [
        {"case_id": case_id, "nodes": nodes}
        for case_id, nodes in registry_owners.items()
        if len(nodes) > 1
    ]
    case_ids = set(case_owners)
    registry_ids = set(registry_owners)
    missing_from_fragments = sorted(registry_ids - case_ids)
    unregistered_cases = sorted(case_ids - registry_ids)
    scan_complete = not unavailable
    disjoint = not duplicates
    ownership_valid = not misplaced and not misplaced_registry
    registry_complete = (
        not missing_from_fragments
        and not unregistered_cases
        and not duplicate_registry
        and not misplaced_registry
    )
    derived_integrity = all(
        all(value == 0 for value in values.values())
        for values in orphan_counts.values()
    ) and scan_complete
    reconstruction_count_matches = (
        observed_total == len(case_ids)
        and registry_total == len(registry_ids)
        and len(case_ids) == len(registry_ids)
    )
    checks = {
        "all_nodes_scanned": scan_complete,
        "city_ownership_matches_node": ownership_valid,
        "fragments_are_disjoint": disjoint,
        "registry_matches_case_fragments": registry_complete,
        "derived_records_have_local_parent": derived_integrity,
        "observed_union_count_matches_registry": reconstruction_count_matches,
    }
    return {
        "valid_for_observed_rows": all(checks.values()),
        "checks": checks,
        "observed_case_rows": observed_total,
        "unique_case_ids": len(case_ids),
        "registry_rows": registry_total,
        "registry_case_ids": len(registry_ids),
        "duplicates": duplicates,
        "duplicate_registry": duplicate_registry,
        "missing_from_fragments": missing_from_fragments,
        "unregistered_cases": unregistered_cases,
        "misplaced_cases": misplaced,
        "misplaced_registry": misplaced_registry,
        "orphan_counts": orphan_counts,
        "unavailable_nodes": unavailable,
        "nodes": node_rows,
        "scope_note": "The separate case_registry table detects case rows missing while their owner-node registry entry survives. Registry and case data are co-located, so total loss of a city database or simultaneous loss of both records cannot be detected without an external backup or independent registry.",
    }


class DistributedWrite(BaseModel):
    label: str = Field(min_length=2, max_length=120)
    value: str = Field(min_length=1, max_length=2000)
    participants: list[str] = Field(min_length=2, max_length=3)

@app.post("/api/distributed/two-phase-commit")
def two_phase_commit(data: DistributedWrite, user=Depends(require_roles("admin"))):
    import psycopg
    from psycopg import sql
    from psycopg.types.json import Jsonb

    participants = list(dict.fromkeys(data.participants))
    if len(participants) < 2 or any(node not in CITIES for node in participants):
        raise HTTPException(400, "Choose at least two valid city nodes")

    gid = "pt_" + uuid4().hex
    coordinator = participants[0]
    journaled = []
    for node in participants:
        try:
            with connection(node) as conn:
                conn.execute(
                    """
                    insert into distributed_transactions
                        (gid, coordinator, participants, decision, state, created_by)
                    values (%s, %s, %s, 'preparing', 'preparing', %s)
                    """,
                    (gid, coordinator, Jsonb(participants), user["id"]),
                )
            journaled.append(node)
        except Exception as exc:
            for saved_node in journaled:
                try:
                    with connection(saved_node) as conn:
                        conn.execute(
                            "update distributed_transactions set decision='rollback', state='rolled_back', updated_at=now() where gid=%s",
                            (gid,),
                        )
                except Exception:
                    pass
            raise HTTPException(
                503,
                {"message": "Could not persist the transaction journal on every participant. No participant was prepared.", "gid": gid},
            ) from exc

    prepared = []
    prepare_error = None
    for node in participants:
        participant_gid = f"{gid}_{node}"
        try:
            with psycopg.connect(settings.databases[node], autocommit=True, connect_timeout=4) as conn:
                conn.execute("begin")
                conn.execute(
                    """
                    insert into distributed_records
                        (gid, label, value, coordinator, created_by)
                    values (%s, %s, %s, %s, %s)
                    """,
                    (gid, data.label, data.value, coordinator, user["id"]),
                )
                conn.execute(sql.SQL("PREPARE TRANSACTION {}").format(sql.Literal(participant_gid)))
            prepared.append(node)
        except Exception as exc:
            prepare_error = exc
            break

    if prepare_error:
        for node in journaled:
            try:
                with connection(node) as conn:
                    conn.execute(
                        "update distributed_transactions set decision='rollback', state='in_doubt', updated_at=now() where gid=%s",
                        (gid,),
                    )
            except Exception:
                pass
        unresolved = []
        for node in prepared:
            try:
                prepared_transaction_command(node, "ROLLBACK PREPARED", f"{gid}_{node}")
            except Exception:
                unresolved.append(node)
        for node in journaled:
            try:
                with connection(node) as conn:
                    conn.execute(
                        "update distributed_transactions set state=%s, updated_at=now() where gid=%s",
                        ("in_doubt" if unresolved else "rolled_back", gid),
                    )
            except Exception:
                if node not in unresolved:
                    unresolved.append(node)
        raise HTTPException(
            503,
            {
                "message": "Prepare failed; rollback was attempted. Inspect participant journal states and recover any unresolved nodes.",
                "gid": gid,
                "prepared": prepared,
                "unresolved": unresolved,
                "recovery_coordinator": coordinator,
            },
        ) from prepare_error

    for node in participants:
        try:
            with connection(node) as conn:
                conn.execute(
                    "update distributed_transactions set decision='commit', state='in_doubt', updated_at=now() where gid=%s",
                    (gid,),
                )
        except Exception:
            pass

    observed_decisions = set()
    unavailable = []
    journal_count = 0
    for node in participants:
        try:
            with connection(node) as conn:
                journal = conn.execute(
                    "select decision from distributed_transactions where gid=%s",
                    (gid,),
                ).fetchone()
                if journal:
                    journal_count += 1
                    observed_decisions.add(journal["decision"])
        except Exception:
            unavailable.append(node)

    if "commit" in observed_decisions and "rollback" in observed_decisions:
        raise HTTPException(503, {"message": "Conflicting durable coordinator decisions require manual reconciliation.", "gid": gid})
    if "commit" in observed_decisions:
        decision = "commit"
    elif "rollback" in observed_decisions:
        decision = "rollback"
    elif unavailable or journal_count != len(participants):
        raise HTTPException(503, {"message": "The coordinator decision cannot yet be established safely.", "gid": gid, "unavailable_nodes": unavailable})
    else:
        decision = "rollback"

    unresolved = []
    command = "COMMIT PREPARED" if decision == "commit" else "ROLLBACK PREPARED"
    for node in participants:
        try:
            prepared_transaction_command(node, command, f"{gid}_{node}")
        except Exception:
            try:
                with connection(node) as conn:
                    exists = conn.execute(
                        "select gid from distributed_records where gid=%s",
                        (gid,),
                    ).fetchone()
                if decision == "commit" and exists:
                    continue
                if decision == "rollback" and not exists:
                    continue
            except Exception:
                pass
            unresolved.append(node)

    final_state = "in_doubt" if unresolved else ("committed" if decision == "commit" else "rolled_back")
    for node in participants:
        try:
            with connection(node) as conn:
                conn.execute(
                    "update distributed_transactions set decision=%s, state=%s, updated_at=now() where gid=%s",
                    (decision, final_state, gid),
                )
        except Exception:
            if node not in unresolved:
                unresolved.append(node)
    if unresolved:
        raise HTTPException(
            503,
            {
                "message": "The durable decision is recorded; unresolved participants require recovery.",
                "gid": gid,
                "decision": decision,
                "unresolved": unresolved,
                "recovery_coordinator": coordinator,
            },
        )
    return {"gid": gid, "decision": decision, "state": final_state, "participants": participants}


@app.get("/api/distributed/transactions")
def distributed_transactions(user=Depends(require_roles("admin"))):
    grouped = {}
    unavailable = []
    for node in CITIES:
        try:
            with connection(node) as conn:
                rows = conn.execute(
                    """
                    select gid, coordinator, participants, decision, state, created_by,
                           created_at, updated_at
                    from distributed_transactions
                    order by created_at desc limit 100
                    """
                ).fetchall()
                for row in rows:
                    grouped.setdefault(row["gid"], []).append({
                        **row,
                        "source_node": node,
                        "created_at": row["created_at"].isoformat(),
                        "updated_at": row["updated_at"].isoformat(),
                    })
        except Exception:
            unavailable.append(node)

    items = []
    for gid, rows in grouped.items():
        participants = list(rows[0]["participants"])
        decisions = {row["decision"] for row in rows}
        if "commit" in decisions and "rollback" in decisions:
            decision = "conflict"
            state = "in_doubt"
        elif "commit" in decisions:
            decision = "commit"
            state = "committed" if len({row["source_node"] for row in rows}) == len(participants) and all(row["state"] == "committed" for row in rows) else "in_doubt"
        elif "rollback" in decisions:
            decision = "rollback"
            state = "rolled_back" if len({row["source_node"] for row in rows}) == len(participants) and all(row["state"] == "rolled_back" for row in rows) else "in_doubt"
        else:
            decision = "preparing"
            state = "preparing" if len({row["source_node"] for row in rows}) == len(participants) and all(row["state"] == "preparing" for row in rows) else "in_doubt"
        items.append({
            **rows[0],
            "decision": decision,
            "state": state,
            "journal_nodes": sorted({row["source_node"] for row in rows}),
        })
    items.sort(key=lambda row: row["created_at"], reverse=True)
    return {"items": items[:100], "complete": not unavailable, "unavailable_nodes": unavailable}


@app.get("/api/distributed/prepared")
def prepared_transactions(user=Depends(require_roles("admin"))):
    import psycopg
    from psycopg.rows import dict_row
    result = []
    unavailable = []
    for node in CITIES:
        try:
            with psycopg.connect(settings.admin_databases[node], row_factory=dict_row) as conn:
                rows = conn.execute(
                    "select gid, prepared, owner, database from pg_prepared_xacts where database=current_database() order by prepared"
                ).fetchall()
                result.extend([
                    {**row, "city": node, "prepared": row["prepared"].isoformat()}
                    for row in rows
                ])
        except Exception as exc:
            unavailable.append(node)
            result.append({"city": node, "status": "unavailable", "error": type(exc).__name__})
    return {"items": result, "complete": not unavailable, "unavailable_nodes": unavailable}


@app.post("/api/distributed/recover")
def recover_prepared(
    city: str,
    gid: str,
    decision: str | None = None,
    user=Depends(require_roles("admin")),
):
    import psycopg
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb

    if city not in CITIES:
        raise HTTPException(400, "Invalid recovery node")
    if not gid.startswith("pt_") or len(gid) != 35 or not gid[3:].isalnum():
        raise HTTPException(400, "Invalid transaction identifier")
    if decision not in (None, "commit", "rollback"):
        raise HTTPException(400, "Invalid recovery decision")

    journals = {}
    unavailable = []
    for node in CITIES:
        try:
            with connection(node) as conn:
                row = conn.execute(
                    """
                    select gid, coordinator, participants, decision, state, created_by
                    from distributed_transactions where gid=%s
                    """,
                    (gid,),
                ).fetchone()
                if row:
                    journals[node] = row
        except Exception:
            unavailable.append(node)

    if not journals:
        if unavailable:
            raise HTTPException(503, {"message": "No transaction journal could be reached.", "unavailable_nodes": unavailable})
        raise HTTPException(404, "Transaction journal not found")

    canonical = next(iter(journals.values()))
    participants = list(canonical["participants"])
    if not participants or any(node not in CITIES for node in participants):
        raise HTTPException(409, "Transaction journal contains invalid participant metadata")
    decisions = {row["decision"] for row in journals.values() if row["decision"] != "preparing"}
    if decisions == {"commit", "rollback"}:
        raise HTTPException(409, "Participant journals contain conflicting durable decisions")
    if "commit" in decisions:
        durable_decision = "commit"
    elif "rollback" in decisions:
        durable_decision = "rollback"
    elif any(node in unavailable or node not in journals for node in participants):
        raise HTTPException(
            503,
            {
                "message": "No durable decision exists and not every participant journal is reachable. Recovery is waiting safely.",
                "unavailable_nodes": unavailable,
            },
        )
    else:
        durable_decision = "rollback"

    if decision and decision != durable_decision:
        raise HTTPException(409, "Recovery cannot override the durable participant decision")

    journal_unresolved = []
    for node in participants:
        try:
            with connection(node) as conn:
                conn.execute(
                    """
                    insert into distributed_transactions
                        (gid, coordinator, participants, decision, state, created_by)
                    values (%s, %s, %s, %s, 'in_doubt', %s)
                    on conflict(gid) do update
                    set decision=excluded.decision, state='in_doubt', updated_at=now()
                    """,
                    (gid, canonical["coordinator"], Jsonb(participants), durable_decision, canonical["created_by"]),
                )
        except Exception:
            journal_unresolved.append(node)

    unresolved = list(journal_unresolved)
    command = "COMMIT PREPARED" if durable_decision == "commit" else "ROLLBACK PREPARED"
    for node in participants:
        if node in journal_unresolved:
            continue
        participant_gid = f"{gid}_{node}"
        try:
            with psycopg.connect(settings.admin_databases[node], row_factory=dict_row) as conn:
                prepared = conn.execute(
                    "select gid from pg_prepared_xacts where gid=%s and database=current_database()",
                    (participant_gid,),
                ).fetchone()
                record = conn.execute(
                    "select gid from distributed_records where gid=%s",
                    (gid,),
                ).fetchone()
            if prepared:
                prepared_transaction_command(node, command, participant_gid)
            elif durable_decision == "commit" and not record:
                unresolved.append(node)
            elif durable_decision == "rollback" and record:
                unresolved.append(node)
        except Exception:
            unresolved.append(node)

    final_state = "in_doubt" if unresolved else ("committed" if durable_decision == "commit" else "rolled_back")
    for node in participants:
        if node in journal_unresolved:
            continue
        try:
            with connection(node) as conn:
                conn.execute(
                    "update distributed_transactions set state=%s, updated_at=now() where gid=%s",
                    (final_state, gid),
                )
                log_event(
                    conn,
                    user,
                    "transaction.recovery",
                    "distributed_transaction",
                    gid,
                    f"{durable_decision}; unresolved={','.join(unresolved)}",
                )
        except Exception:
            if node not in unresolved:
                unresolved.append(node)

    final_state = "in_doubt" if unresolved else ("committed" if durable_decision == "commit" else "rolled_back")
    return {"gid": gid, "decision": durable_decision, "state": final_state, "unresolved": sorted(set(unresolved))}


@app.post("/api/database/concurrency/demo")
def concurrency_demo(city: str, user=Depends(require_roles("admin"))):
    import psycopg
    from psycopg.rows import dict_row

    if city not in CITIES:
        raise HTTPException(400, "Select a valid city node")
    probe_id = str(uuid4())
    with connection(city) as conn:
        conn.execute("insert into concurrency_lab(id, value) values (%s, 0)", (probe_id,))

    first = None
    second = None
    snapshot_before = None
    snapshot_after = None
    writer_value = None
    lock_conflict = False
    probe_cleaned_up = False
    try:
        first = psycopg.connect(settings.databases[city], autocommit=True, connect_timeout=4, row_factory=dict_row)
        second = psycopg.connect(settings.databases[city], autocommit=True, connect_timeout=4, row_factory=dict_row)

        first.execute("begin isolation level repeatable read")
        snapshot_before = first.execute(
            "select value from concurrency_lab where id=%s",
            (probe_id,),
        ).fetchone()["value"]
        second.execute("begin")
        second.execute(
            "update concurrency_lab set value=1 where id=%s",
            (probe_id,),
        )
        second.execute("commit")
        snapshot_after = first.execute(
            "select value from concurrency_lab where id=%s",
            (probe_id,),
        ).fetchone()["value"]
        first.execute("commit")

        first.execute("begin")
        first.execute(
            "select id from concurrency_lab where id=%s for update",
            (probe_id,),
        ).fetchone()
        second.execute("begin")
        try:
            second.execute(
                "select id from concurrency_lab where id=%s for update nowait",
                (probe_id,),
            ).fetchone()
        except psycopg.errors.LockNotAvailable:
            lock_conflict = True
            second.execute("rollback")
        first.execute("rollback")

        with connection(city) as conn:
            writer_value = conn.execute(
                "select value from concurrency_lab where id=%s",
                (probe_id,),
            ).fetchone()["value"]
            log_event(conn, user, "database.concurrency_demo", "concurrency_lab", probe_id, "Repeatable-read snapshot and NOWAIT row-lock test")
    except Exception as exc:
        raise HTTPException(503, "The concurrency demonstration could not complete on the selected node") from exc
    finally:
        for handle in (second, first):
            if handle is not None:
                try:
                    handle.execute("rollback")
                except Exception:
                    pass
                handle.close()
        try:
            with psycopg.connect(settings.admin_databases[city]) as cleanup_conn:
                cleanup_conn.execute("delete from concurrency_lab where id=%s", (probe_id,))
            probe_cleaned_up = True
        except Exception:
            probe_cleaned_up = False

    return {
        "city": city,
        "isolation_level": "repeatable read",
        "snapshot_before_concurrent_commit": snapshot_before,
        "snapshot_after_concurrent_commit": snapshot_after,
        "writer_committed_value": writer_value,
        "mvcc_snapshot_preserved": snapshot_before == snapshot_after and writer_value == 1,
        "row_lock_conflict_observed": lock_conflict,
        "probe_cleaned_up": probe_cleaned_up,
    }


@app.get("/api/database/fdw")
def fdw_query(
    kind: str = Query("cases", pattern="^(cases|people|evidence)$"),
    city: str | None = None,
    q: str = Query("", max_length=100),
    limit: int = Query(50, ge=1, le=100),
    user=Depends(current_user),
):
    if city and city not in CITIES:
        raise HTTPException(400, "Unknown city")
    coordinator = None
    for candidate in CITIES:
        try:
            with connection(candidate) as probe:
                probe.execute("select 1")
            coordinator = candidate
            break
        except Exception:
            continue
    if coordinator is None:
        raise HTTPException(503, "No city node is available to coordinate the FDW query")

    selected = [city] if city else list(CITIES)
    items = []
    unavailable = []
    try:
        with connection(coordinator) as conn:
            conn.execute("set statement_timeout = '7000ms'")
            for source in selected:
                schema = "public" if source == coordinator else f"fdw_{source}"
                try:
                    with conn.transaction():
                        if kind == "cases":
                            rows = conn.execute(
                                f"""
                                select id::text as id, case_number, title, status, priority, category,
                                       created_at, '{source}'::text as source_node
                                from {schema}.cases
                                where (%s='' or title ilike %s or case_number ilike %s)
                                order by created_at desc limit %s
                                """,
                                (q, f"%{q}%", f"%{q}%", limit),
                            ).fetchall()
                        elif kind == "people":
                            rows = conn.execute(
                                f"""
                                select p.id::text as id, p.case_id::text as case_id, p.full_name,
                                       p.relationship, p.phone, p.details, p.created_at,
                                       c.case_number, c.title as case_title, '{source}'::text as source_node
                                from {schema}.case_people p join {schema}.cases c on c.id=p.case_id
                                where (%s='' or p.full_name ilike %s or c.case_number ilike %s)
                                order by p.created_at desc limit %s
                                """,
                                (q, f"%{q}%", f"%{q}%", limit),
                            ).fetchall()
                        else:
                            rows = conn.execute(
                                f"""
                                select e.id::text as id, e.case_id::text as case_id, e.title,
                                       e.evidence_type, e.reference_code, e.description, e.created_at,
                                       c.case_number, c.title as case_title, latest.to_handler as current_handler,
                                       '{source}'::text as source_node
                                from {schema}.evidence e join {schema}.cases c on c.id=e.case_id
                                left join lateral (
                                    select to_handler from {schema}.evidence_custody_events
                                    where evidence_id=e.id order by created_at desc, id desc limit 1
                                ) latest on true
                                where (%s='' or e.title ilike %s or e.reference_code ilike %s or c.case_number ilike %s)
                                order by e.created_at desc limit %s
                                """,
                                (q, f"%{q}%", f"%{q}%", f"%{q}%", limit),
                            ).fetchall()
                        items.extend([
                            {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row.items()}
                            for row in rows
                        ])
                except Exception:
                    unavailable.append(source)
    except Exception as exc:
        raise HTTPException(503, "The selected FDW coordinator became unavailable") from exc
    items.sort(key=lambda row: row.get("created_at", ""), reverse=True)
    return {
        "kind": kind,
        "coordinator": coordinator,
        "items": items[:limit],
        "complete": not unavailable,
        "unavailable_nodes": unavailable,
    }


@app.get("/api/database/replication/verify")
def verify_replication(user=Depends(require_roles("admin"))):
    import psycopg
    from psycopg.rows import dict_row
    snapshots = {}
    unavailable = []
    topology = {}
    for node in CITIES:
        try:
            with psycopg.connect(settings.admin_databases[node], row_factory=dict_row) as conn:
                rows = conn.execute(
                    "select code, label, category, active from reference_catalog order by code"
                ).fetchall()
                snapshots[node] = [(row["code"], row["label"], row["category"], row["active"]) for row in rows]
                topology[node] = {
                    "publications": [
                        row["pubname"] for row in conn.execute(
                            "select pubname from pg_publication order by pubname"
                        ).fetchall()
                    ],
                    "subscriptions": [
                        {
                            "name": row["subname"],
                            "enabled": row["subenabled"],
                            "workers": row["workers"],
                        }
                        for row in conn.execute(
                            """
                            select s.subname, s.subenabled,
                                   (select count(*) from pg_stat_subscription w where w.subid=s.oid) as workers
                            from pg_subscription s order by s.subname
                            """
                        ).fetchall()
                    ],
                    "senders": [
                        dict(row) for row in conn.execute(
                            """
                            select application_name, state, sync_state, sent_lsn::text,
                                   write_lsn::text, flush_lsn::text, replay_lsn::text
                            from pg_stat_replication order by application_name
                            """
                        ).fetchall()
                    ],
                    "replication_slots": [
                        dict(row) for row in conn.execute(
                            """
                            select slot_name, slot_type, active, restart_lsn::text
                            from pg_replication_slots order by slot_name
                            """
                        ).fetchall()
                    ],
                }
        except Exception as exc:
            unavailable.append(node)
            topology[node] = {"status": "unavailable", "error": type(exc).__name__}
    source = snapshots.get("lahore")
    comparisons = {}
    if source is not None:
        for node in ("karachi", "islamabad"):
            if node in snapshots:
                comparisons[node] = {
                    "matches_publisher": snapshots[node] == source,
                    "publisher_rows": len(source),
                    "subscriber_rows": len(snapshots[node]),
                    "missing_codes": sorted({row[0] for row in source} - {row[0] for row in snapshots[node]}),
                    "unexpected_codes": sorted({row[0] for row in snapshots[node]} - {row[0] for row in source}),
                }
    publisher_topology = topology.get("lahore", {})
    publisher_ready = "paktrace_reference_pub" in publisher_topology.get("publications", [])
    senders_ready = len(publisher_topology.get("senders", [])) >= 2
    slots = {row["slot_name"]: row["active"] for row in publisher_topology.get("replication_slots", [])}
    subscriber_checks = {}
    for node in ("karachi", "islamabad"):
        expected = f"paktrace_reference_{node}"
        subscription = next(
            (row for row in topology.get(node, {}).get("subscriptions", []) if row["name"] == expected),
            None,
        )
        subscriber_checks[node] = {
            "subscription_exists": subscription is not None,
            "enabled": bool(subscription and subscription["enabled"]),
            "apply_worker_active": bool(subscription and subscription["workers"] > 0),
            "slot_active": bool(slots.get(expected)),
        }
    topology_ready = (
        publisher_ready
        and senders_ready
        and all(
            check["subscription_exists"] and check["enabled"]
            and check["apply_worker_active"] and check["slot_active"]
            for check in subscriber_checks.values()
        )
    )
    data_matches = not unavailable and all(
        item["matches_publisher"] for item in comparisons.values()
    ) and len(comparisons) == 2
    return {
        "complete": not unavailable,
        "unavailable_nodes": unavailable,
        "publisher": "lahore",
        "publication": "paktrace_reference_pub",
        "comparisons": comparisons,
        "checks": {
            "publisher_publication_exists": publisher_ready,
            "two_wal_senders_active": senders_ready,
            "subscriber_workers_and_slots_active": subscriber_checks,
            "reference_rows_match": data_matches,
        },
        "synchronized": data_matches and topology_ready,
        "nodes": topology,
        "scope_note": "Only reference_catalog is replicated. Case, person, evidence, assignment and custody ownership remain local to their authoritative city node.",
    }


@app.get("/api/database/replication")
def replication_state(user=Depends(require_roles("admin"))):
    import psycopg
    from psycopg.rows import dict_row
    output = []
    unavailable = []
    for node in CITIES:
        try:
            with psycopg.connect(settings.admin_databases[node], row_factory=dict_row) as conn:
                pubs = conn.execute("select pubname from pg_publication order by pubname").fetchall()
                subs = conn.execute("select subname, subenabled from pg_subscription order by subname").fetchall()
                workers = conn.execute(
                    """
                    select subname, received_lsn::text, latest_end_lsn::text, latest_end_time
                    from pg_stat_subscription order by subname
                    """
                ).fetchall()
                senders = conn.execute(
                    """
                    select application_name, state, sync_state, sent_lsn::text,
                           write_lsn::text, flush_lsn::text, replay_lsn::text
                    from pg_stat_replication order by application_name
                    """
                ).fetchall()
                slots = conn.execute(
                    "select slot_name, slot_type, active, restart_lsn::text from pg_replication_slots order by slot_name"
                ).fetchall()
                output.append({
                    "city": node,
                    "status": "online",
                    "publications": [row["pubname"] for row in pubs],
                    "subscriptions": [row["subname"] for row in subs],
                    "workers": [
                        {**row, "latest_end_time": row["latest_end_time"].isoformat() if row["latest_end_time"] else None}
                        for row in workers
                    ],
                    "senders": [dict(row) for row in senders],
                    "replication_slots": [dict(row) for row in slots],
                })
        except Exception as exc:
            unavailable.append(node)
            output.append({"city": node, "status": "unavailable", "error": type(exc).__name__})
    return {"nodes": output, "complete": not unavailable, "unavailable_nodes": unavailable}
