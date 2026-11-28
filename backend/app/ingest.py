from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit
from .connectors.base import InboundMessage
from .models import Connector, Conversation, Engagement, Message, now

LIVE = ("approved", "active", "paused")


def _norm(s: str) -> str:
    return s.strip().lstrip("@").lower()


def find_engagement(db: Session, msg: InboundMessage) -> Engagement | None:
    keys = {_norm(msg.sender_id), _norm(msg.sender_handle), _norm(msg.chat_id)} - {""}
    rows = db.scalars(
        select(Engagement).join(Connector, Connector.id == Engagement.connector_id)
        .where(Connector.platform == msg.platform, Engagement.status.in_(LIVE))
        .order_by(Engagement.id.desc())
    ).all()
    for e in rows:
        if _norm(e.target_identifier) in keys:
            return e
    return None


def ingest(db: Session, msg: InboundMessage) -> Message | None:
    """Store an inbound message for the matching approved engagement. Unmatched chats are ignored."""
    eng = find_engagement(db, msg)
    if not eng:
        audit.log(db, "system", "inbound_unmatched", entity="connector", platform=msg.platform)
        db.commit()
        return None
    conv = db.scalar(select(Conversation).where(Conversation.engagement_id == eng.id,
                                                Conversation.external_chat_id == msg.chat_id))
    if not conv:
        conv = Conversation(engagement_id=eng.id, platform=msg.platform, external_chat_id=msg.chat_id)
        db.add(conv)
        db.flush()
        audit.log(db, "system", "conversation_opened", entity="conversation", entity_id=conv.id,
                  engagement_id=eng.id)
    if msg.platform_message_id and db.scalar(select(Message.id).where(
            Message.conversation_id == conv.id, Message.direction == "in",
            Message.platform_message_id == msg.platform_message_id)):
        return None
    m = Message(conversation_id=conv.id, direction="in", author="suspect",
                platform_message_id=msg.platform_message_id, text=msg.text,
                attachments_json=msg.attachments, sent_at=msg.sent_at, received_at=now())
    db.add(m)
    if eng.status == "approved":
        eng.status = "active"
    db.flush()
    audit.log(db, "suspect", "message_in", entity="message", entity_id=m.id,
              conversation_id=conv.id, length=len(msg.text))
    db.commit()
    return m
