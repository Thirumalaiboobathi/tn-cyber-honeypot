import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app import audit
from app.connectors.base import InboundMessage
from app.connectors.telegram import parse_update
from app.db import SessionLocal
from app.ingest import ingest
from app.models import Case, Connector, Engagement, Message, User
from app.security import hash_password, verify_password


def test_password_hash():
    h = hash_password("s3cret")
    assert h != "s3cret" and verify_password("s3cret", h) and not verify_password("x", h)


def test_parse_update():
    m = parse_update({"update_id": 1, "message": {"message_id": 5, "date": 1700000000, "text": "hi",
                      "chat": {"id": 42}, "from": {"id": 42, "username": "Scammer"}}})
    assert (m.chat_id, m.sender_handle, m.text, m.platform_message_id) == ("42", "scammer", "hi", "5")
    assert parse_update({"update_id": 2}) is None


def test_audit_log_append_only():
    with SessionLocal() as db:
        audit.log(db, "system", "test_event")
        db.commit()
        for sql in ("UPDATE audit_log SET action='x'", "DELETE FROM audit_log", "TRUNCATE audit_log"):
            with pytest.raises(DBAPIError):
                db.execute(text(sql))
            db.rollback()


def test_ingest_and_message_immutable():
    with SessionLocal() as db:
        u = db.query(User).first() or User(email="t@x.io", password_hash="x", role="investigator")
        db.add(u)
        db.flush()
        case = Case(reference=f"T-{u.id}-{db.query(Case).count()}", created_by=u.id)
        conn = Connector(platform="telegram", account_label="t")
        db.add_all([case, conn])
        db.flush()
        eng = Engagement(case_id=case.id, connector_id=conn.id, target_identifier="@Bad_Guy",
                         objective="o", status="approved")
        db.add(eng)
        db.commit()
        msg = InboundMessage("telegram", "777", "777", "bad_guy", "pay me", "9")
        m = ingest(db, msg)
        assert m and m.direction == "in" and eng.status == "active"
        assert ingest(db, msg) is None  # dedup
        assert ingest(db, InboundMessage("telegram", "1", "1", "other", "hi", "1")) is None
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE messages SET text='edited' WHERE id=:i"), {"i": m.id})
        db.rollback()
        db.execute(text("UPDATE messages SET delivery_status='read' WHERE id=:i"), {"i": m.id})
        db.commit()
        with pytest.raises(DBAPIError):
            db.execute(text("DELETE FROM messages WHERE id=:i"), {"i": m.id})
        db.rollback()
        assert db.get(Message, m.id).text == "pay me"
