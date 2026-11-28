"""init schema + immutability triggers"""
from alembic import op
from app import models  # noqa
from app.db import Base

revision = "0001"
down_revision = None


def upgrade():
    Base.metadata.create_all(op.get_bind())
    op.execute("""
    CREATE FUNCTION audit_log_block() RETURNS trigger AS $$
    BEGIN RAISE EXCEPTION 'audit_log is append-only'; END; $$ LANGUAGE plpgsql;
    CREATE TRIGGER audit_log_no_mod BEFORE UPDATE OR DELETE ON audit_log
      FOR EACH ROW EXECUTE FUNCTION audit_log_block();
    CREATE TRIGGER audit_log_no_truncate BEFORE TRUNCATE ON audit_log
      FOR EACH STATEMENT EXECUTE FUNCTION audit_log_block();

    CREATE FUNCTION messages_immutable() RETURNS trigger AS $$
    BEGIN
      IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'messages are immutable'; END IF;
      IF (NEW.id, NEW.conversation_id, NEW.direction, NEW.author, NEW.platform_message_id, NEW.text,
          NEW.attachments_json::text, NEW.sent_at, NEW.received_at)
         IS DISTINCT FROM
         (OLD.id, OLD.conversation_id, OLD.direction, OLD.author, OLD.platform_message_id, OLD.text,
          OLD.attachments_json::text, OLD.sent_at, OLD.received_at)
      THEN RAISE EXCEPTION 'messages are immutable (only delivery_status may change)'; END IF;
      RETURN NEW;
    END; $$ LANGUAGE plpgsql;
    CREATE TRIGGER messages_no_mod BEFORE UPDATE OR DELETE ON messages
      FOR EACH ROW EXECUTE FUNCTION messages_immutable();
    """)


def downgrade():
    op.execute("DROP TRIGGER IF EXISTS audit_log_no_truncate ON audit_log; DROP TRIGGER IF EXISTS audit_log_no_mod ON audit_log; DROP TRIGGER IF EXISTS messages_no_mod ON messages;")
    Base.metadata.drop_all(op.get_bind())
    op.execute("DROP FUNCTION IF EXISTS audit_log_block(); DROP FUNCTION IF EXISTS messages_immutable();")
