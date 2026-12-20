from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import admin, auth, billing, exams, learning, parent, public, tutor
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if engine.dialect.name == "postgresql":
        with engine.connect() as lock_conn:
            lock_conn.execute(text("SELECT pg_advisory_lock(84729103)"))
            lock_conn.commit()
            try:
                Base.metadata.create_all(bind=engine)
                with SessionLocal() as db:
                    seed_database(db)
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(84729103)"))
                lock_conn.commit()
    else:
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_database(db)
    yield


app = FastAPI(
    title="без Шпор API",
    version="1.0.0",
    description="Бэкенд ИИ-школы подготовки к ЕГЭ и ОГЭ по математике и информатике",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for _r in (
    public.router,
    auth.router,
    learning.router,
    exams.router,
    tutor.router,
    billing.router,
    parent.router,
    admin.router,
):
    app.include_router(_r)
