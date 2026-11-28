from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit, llm
from ..connectors.registry import get_connector
from ..db import get_db
from ..models import Case, Connector, Conversation, Engagement, Message, User, now
from ..poller import set_status
from ..security import any_user, make_token, verify_password

router = APIRouter()


def row(o, *cols):
    return {c: getattr(o, c) for c in cols}


# ---- auth
class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not verify_password(body.password, u.password_hash):
        audit.log(db, "system", "login_failed", entity="user")
        db.commit()
        raise HTTPException(401, "Invalid credentials")
    audit.log(db, u.role, "login", actor_id=u.id, entity="user", entity_id=u.id)
    db.commit()
    return {"token": make_token(u), "role": u.role, "email": u.email}


@router.get("/auth/me")
def me(u: User = Depends(any_user)):
    return row(u, "id", "email", "role")


# ---- cases
CASE_COLS = ("id", "reference", "crime_category", "platform", "profile_identifier", "phone", "username",
             "website_url", "background", "previous_refs", "created_at")


class CaseIn(BaseModel):
    reference: str
    crime_category: str = ""
    platform: str = ""
    profile_identifier: str = ""
    phone: str = ""
    username: str = ""
    website_url: str = ""
    background: str = ""
    previous_refs: str = ""


@router.get("/cases")
def list_cases(db: Session = Depends(get_db), u: User = Depends(any_user)):
    return [row(c, *CASE_COLS) for c in db.scalars(select(Case).order_by(Case.id.desc()))]


@router.post("/cases")
def create_case(body: CaseIn, db: Session = Depends(get_db), u: User = Depends(any_user)):
    if db.scalar(select(Case.id).where(Case.reference == body.reference)):
        raise HTTPException(409, "Case reference already exists")
    c = Case(**body.model_dump(), created_by=u.id)
    db.add(c)
    db.flush()
    audit.log(db, u.role, "case_create", actor_id=u.id, entity="case", entity_id=c.id)
    db.commit()
    return row(c, *CASE_COLS)


@router.get("/cases/{cid}")
def get_case(cid: int, db: Session = Depends(get_db), u: User = Depends(any_user)):
    c = db.get(Case, cid)
    if not c:
        raise HTTPException(404)
    return row(c, *CASE_COLS)


# ---- connectors
CONN_COLS = ("id", "platform", "account_label", "status", "status_reason", "last_checked_at")


@router.get("/connectors")
def list_connectors(db: Session = Depends(get_db), u: User = Depends(any_user)):
    return [row(c, *CONN_COLS) for c in db.scalars(select(Connector).order_by(Connector.id))]


@router.post("/connectors/{cid}/check")
async def check_connector(cid: int, db: Session = Depends(get_db), u: User = Depends(any_user)):
    c = db.get(Connector, cid)
    if not c:
        raise HTTPException(404)
    st = await get_connector(c.platform).status()
    set_status(c.platform, st)
    db.refresh(c)
    return row(c, *CONN_COLS)


# ---- engagements
ENG_COLS = ("id", "case_id", "connector_id", "target_identifier", "objective", "scope_json", "status",
            "approved_by", "created_at")
SCOPE_KEYS = ("collect_identifiers", "collect_payment_details", "collect_links", "collect_personal_claims",
              "request_documents", "contact_new_accounts")


class EngagementIn(BaseModel):
    case_id: int
    connector_id: int
    target_identifier: str
    objective: str
    scope_json: dict = {}


@router.get("/engagements")
def list_engagements(case_id: int | None = None, db: Session = Depends(get_db), u: User = Depends(any_user)):
    q = select(Engagement).order_by(Engagement.id.desc())
    if case_id:
        q = q.where(Engagement.case_id == case_id)
    return [row(e, *ENG_COLS) for e in db.scalars(q)]


@router.post("/engagements")
def create_engagement(body: EngagementIn, db: Session = Depends(get_db), u: User = Depends(any_user)):
    if not db.get(Case, body.case_id) or not db.get(Connector, body.connector_id):
        raise HTTPException(404, "Case or connector not found")
    scope = {k: bool(body.scope_json.get(k, False)) for k in SCOPE_KEYS}
    e = Engagement(case_id=body.case_id, connector_id=body.connector_id,
                   target_identifier=body.target_identifier, objective=body.objective, scope_json=scope)
    db.add(e)
    db.flush()
    audit.log(db, u.role, "engagement_create", actor_id=u.id, entity="engagement", entity_id=e.id)
    db.commit()
    return row(e, *ENG_COLS)


@router.post("/engagements/{eid}/approve")
def approve_engagement(eid: int, db: Session = Depends(get_db), u: User = Depends(any_user)):
    e = db.get(Engagement, eid)
    if not e:
        raise HTTPException(404)
    if e.status != "draft":
        raise HTTPException(409, f"Cannot approve from status {e.status}")
    e.status, e.approved_by = "approved", u.id
    audit.log(db, u.role, "engagement_approve", actor_id=u.id, entity="engagement", entity_id=e.id,
              scope=e.scope_json)
    db.commit()
    return row(e, *ENG_COLS)


# ---- conversations
CONV_COLS = ("id", "engagement_id", "platform", "external_chat_id", "status", "created_at")
MSG_COLS = ("id", "conversation_id", "direction", "author", "platform_message_id", "text",
            "attachments_json", "sent_at", "received_at", "delivery_status")


@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db), u: User = Depends(any_user)):
    out = []
    for c in db.scalars(select(Conversation).order_by(Conversation.id.desc())):
        e = db.get(Engagement, c.engagement_id)
        case = db.get(Case, e.case_id)
        out.append({**row(c, *CONV_COLS), "case_reference": case.reference, "target": e.target_identifier})
    return out


@router.get("/conversations/{cid}")
def get_conversation(cid: int, db: Session = Depends(get_db), u: User = Depends(any_user)):
    c = db.get(Conversation, cid)
    if not c:
        raise HTTPException(404)
    msgs = db.scalars(select(Message).where(Message.conversation_id == cid).order_by(Message.id))
    return {**row(c, *CONV_COLS), "messages": [row(m, *MSG_COLS) for m in msgs]}


class SendIn(BaseModel):
    text: str


@router.post("/conversations/{cid}/messages")
async def investigator_send(cid: int, body: SendIn, db: Session = Depends(get_db),
                            u: User = Depends(any_user)):
    c = db.get(Conversation, cid)
    e = db.get(Engagement, c.engagement_id) if c else None
    if not c:
        raise HTTPException(404)
    if e.status not in ("approved", "active"):
        raise HTTPException(409, "Engagement is not approved/active")
    conn = db.get(Connector, e.connector_id)
    res = await get_connector(conn.platform).send(c.external_chat_id, body.text)
    m = Message(conversation_id=cid, direction="out", author="investigator", text=body.text,
                platform_message_id=res.platform_message_id, sent_at=now(),
                delivery_status="sent" if res.ok else "failed")
    db.add(m)
    db.flush()
    audit.log(db, u.role, "message_out", actor_id=u.id, entity="message", entity_id=m.id,
              conversation_id=cid, ok=res.ok, error=res.error)
    db.commit()
    return row(m, *MSG_COLS)


# ---- audit + llm
@router.get("/llm/ping")
def llm_ping(u: User = Depends(any_user)):
    try:
        return {"ok": True, "reply": llm.ping()}
    except Exception as e:
        raise HTTPException(502, f"LLM error: {type(e).__name__}: {e}")


@router.get("/audit")
def audit_list(limit: int = 100, db: Session = Depends(get_db), u: User = Depends(any_user)):
    from ..models import AuditLog
    return [row(a, "id", "ts", "actor_type", "actor_id", "action", "entity", "entity_id", "detail")
            for a in db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit))]


_ = datetime  # keep import for response typing
