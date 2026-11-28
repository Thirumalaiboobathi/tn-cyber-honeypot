import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import poller
from .config import settings
from .db import SessionLocal
from .models import User
from .routers.api import router
from .security import hash_password


def seed_users() -> None:
    with SessionLocal() as db:
        for email, pw, role in (
            (settings.seed_admin_email, settings.seed_admin_password, "admin"),
            (settings.seed_investigator_email, settings.seed_investigator_password, "investigator"),
        ):
            if email and pw and not db.scalar(select(User.id).where(User.email == email.lower())):
                db.add(User(email=email.lower(), password_hash=hash_password(pw), role=role))
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_users()
    tasks = poller.start_all()
    yield
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(title="Honeypot API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"],
                   allow_headers=["*"])
app.include_router(router)


@app.get("/health")
def health():
    return {"ok": True}
