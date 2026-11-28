import asyncio
import logging

from sqlalchemy import select

from .connectors.base import CONNECTED
from .connectors.registry import get_connector, supported
from .db import SessionLocal
from .ingest import ingest
from .models import Connector, now

log = logging.getLogger("poller")


def set_status(platform: str, st) -> None:
    with SessionLocal() as db:
        c = db.scalar(select(Connector).where(Connector.platform == platform))
        if not c:
            c = Connector(platform=platform)
            db.add(c)
        c.status, c.status_reason, c.last_checked_at = st.status, st.reason, now()
        if st.account_label:
            c.account_label = st.account_label
        db.commit()


async def run_platform(platform: str) -> None:
    conn = get_connector(platform)
    while True:
        st = await conn.status()
        set_status(platform, st)
        if st.status != CONNECTED:
            await asyncio.sleep(30)
            continue
        try:
            while True:
                for msg in await conn.receive():
                    with SessionLocal() as db:
                        ingest(db, msg)
        except asyncio.CancelledError:
            raise
        except Exception as e:  # reconnect through the status check
            log.warning("poll error on %s: %s", platform, type(e).__name__)
            await asyncio.sleep(5)


def start_all() -> list[asyncio.Task]:
    return [asyncio.create_task(run_platform(p)) for p in supported()]
