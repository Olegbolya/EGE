from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, select, text

from app.config import settings
from app.content_governance import (
    DEFAULT_PREVIEW_CHANNELS,
    compute_norm_hash,
    compute_raw_hash,
    compute_structural_family_id,
    infer_answer_type,
    map_legacy_origin,
)
from app.database import Base, SessionLocal, engine
from app.models import Task
from app.routers import operations, privacy, feedback_review, content, admin, auth, social, beta, billing, exams, learning, parent, public, tutor
from app.seed import seed_database


def _apply_schema_migrations(target_engine) -> None:
    """Idempotent ADD COLUMN migrations for SQLite & PostgreSQL without dropping data."""
    is_pg = target_engine.dialect.name == "postgresql"
    json_type = "JSON"
    bool_false = "FALSE"
    bool_true = "TRUE"
    ts_type = "TIMESTAMP"

    migrations: dict[str, list[tuple[str, str]]] = {
        "tasks": [
            ("legacy_source", "VARCHAR(40)"),
            ("origin", "VARCHAR(32) DEFAULT 'legacy_unknown'"),
            ("rights_status", "VARCHAR(24) DEFAULT 'unknown'"),
            ("review_status", "VARCHAR(24) DEFAULT 'draft'"),
            ("subject_review_status", "VARCHAR(24) DEFAULT 'draft'"),
            ("editorial_review_status", "VARCHAR(24) DEFAULT 'draft'"),
            ("audio_review_status", "VARCHAR(24) DEFAULT 'draft'"),
            ("commercial_publish_allowed", f"BOOLEAN DEFAULT {bool_false}"),
            ("external_ai_allowed", f"BOOLEAN DEFAULT {bool_false}"),
            ("rights_basis_id", "INTEGER"),
            ("publish_status", "VARCHAR(24) DEFAULT 'blocked'"),
            ("allowed_channels", f"{json_type} DEFAULT '[]'"),
            ("answer_type", "VARCHAR(32)"),
            ("answer_spec", json_type),
            ("family_id", "VARCHAR(80)"),
            ("template_version", "VARCHAR(32)"),
            ("seed_value", "INTEGER"),
            ("parameters", json_type),
            ("raw_hash", "VARCHAR(64)"),
            ("norm_hash", "VARCHAR(64)"),
            ("territory", "VARCHAR(32) DEFAULT 'unknown'"),
            ("term_type", "VARCHAR(24) DEFAULT 'unknown'"),
            ("valid_until", ts_type),
            ("attribution_text", "TEXT"),
            ("responsible_id", "INTEGER"),
            ("content_version_id", "INTEGER"),
        ],
        "beta_daily_spend": [(name, "INTEGER NOT NULL DEFAULT 0") for name in
                             ("llm_reserved_kopeks", "tts_reserved_kopeks", "llm_calls", "tts_calls")],
        "mock_exams": [
            ("mode", "VARCHAR(12) NOT NULL DEFAULT 'quick'"),
            ("answer_draft", "JSON NOT NULL DEFAULT '{}'"),
            ("draft_revision", "INTEGER NOT NULL DEFAULT 0"),
            ("issued_snapshots", "JSON NOT NULL DEFAULT '[]'"),
        ],
        "notifications": [("child_id", "INTEGER REFERENCES users(id) ON DELETE CASCADE")],
        "users": [
            ("is_active", f"BOOLEAN NOT NULL DEFAULT {bool_true}"),
            ("session_version", "INTEGER NOT NULL DEFAULT 0"),
            ("is_owner", f"BOOLEAN NOT NULL DEFAULT {bool_false}"),
            ("beta_cohort", "VARCHAR(12)"),
            ("beta_access_until", ts_type),
            ("beta_guardian_email", "VARCHAR(255)"),
            ("age_category", "VARCHAR(20) DEFAULT 'adult_18_plus'"),
            ("offer_accepted", f"BOOLEAN DEFAULT {bool_false}"),
            ("offer_version", "VARCHAR(40)"),
            ("consent_marketing", f"BOOLEAN DEFAULT {bool_false}"),
            ("consent_recorded_at", ts_type),
            ("email_verified", f"BOOLEAN DEFAULT {bool_false}"),
            ("parent_confirmed_at", ts_type),
            ("parent_consent_status", "VARCHAR(24) DEFAULT 'not_required'"),
            ("parent_consent_version", "VARCHAR(40)"),
            ("parent_stats_enabled", f"BOOLEAN DEFAULT {bool_true}"),
            ("docs_accepted_version", "VARCHAR(40)"),
        ],
        "subscriptions": [
            ("tariff_version", "VARCHAR(32) DEFAULT '2026-03'"),
            ("terms_version", "VARCHAR(40) DEFAULT 'draft-2026-03'"),
            ("terms_snapshot", json_type),
            ("payment_env", "VARCHAR(16) DEFAULT 'demo'"),
        ],
        "npd_receipts": [
            ("payment_env", "VARCHAR(16) DEFAULT 'demo'"),
        ],
        "external_npd_incomes": [
            ("payment_env", "VARCHAR(16) DEFAULT 'production'"),
        ],
        "orders": [
            ("idempotency_key", "VARCHAR(80)"),
            ("payment_method_revoked", f"BOOLEAN DEFAULT {bool_false}"),
            ("refund_status", "VARCHAR(24)"),
            ("refund_amount_rub", "INTEGER"),
            ("npd_receipt_status", "VARCHAR(32)"),
            ("payment_webhook_id", "VARCHAR(80)"),
            ("tariff_version", "VARCHAR(32) DEFAULT '2026-03'"),
            ("terms_version", "VARCHAR(40) DEFAULT 'draft-2026-03'"),
            ("terms_snapshot", json_type),
            ("payment_env", "VARCHAR(16) DEFAULT 'demo'"),
        ],
        "npd_receipts": [
            ("payment_env", "VARCHAR(16) DEFAULT 'demo'"),
        ],
        "external_npd_incomes": [
            ("payment_env", "VARCHAR(16) DEFAULT 'production'"),
        ],
        "rights_bases": [
            ("owner_declaration_ref", "VARCHAR(160)"),
            ("creation_date", "VARCHAR(32)"),
            ("source_commit", "VARCHAR(64)"),
            ("evidence_ref", "VARCHAR(255)"),
            ("human_contribution", "TEXT"),
            ("third_party_components", f"{json_type} DEFAULT '[]'"),
            ("review_date", "VARCHAR(32)"),
            ("reviewer_id", "VARCHAR(120)"),
            ("approved_version_ids", f"{json_type} DEFAULT '[]'"),
            ("scope_meta", json_type),
        ],
        "parent_consent_requests": [
            ("delivery_status", "VARCHAR(24) DEFAULT 'demo_link'"),
            ("email_code_hash", "VARCHAR(64)"),
            ("email_verified_at", ts_type),
            ("parent_action_at", ts_type),
            ("authority_checked_at", ts_type),
            ("authority_verification_method", "VARCHAR(48)"),
        ],
        "test_submissions": [
            ("assessment_id", "INTEGER"),
            ("graded", f"BOOLEAN DEFAULT {bool_true}"),
            ("scoring_revision", "VARCHAR(24) DEFAULT 'v2'"),
            ("needs_regrade", f"BOOLEAN DEFAULT {bool_false}"),
        ],
        "content_versions": [
            ("declared_dependencies", f"{json_type} DEFAULT '[]'"),
        ],
        "assessment_sessions": [
            ("issued_snapshots", f"{json_type} DEFAULT '[]'"),
        ],
    }

    insp = inspect(target_engine)
    existing_tables = set(insp.get_table_names())
    with target_engine.begin() as conn:
        for table_name, cols in migrations.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {c["name"] for c in insp.get_columns(table_name)}
            for col_name, col_ddl in cols:
                if col_name not in existing_cols:
                    ddl_prefix = "ADD COLUMN IF NOT EXISTS" if is_pg else "ADD COLUMN"
                    conn.execute(text(f"ALTER TABLE {table_name} {ddl_prefix} {col_name} {col_ddl}"))


def _backfill_legacy_tasks() -> None:
    """Backfill hashes and honest unverified defaults without ever auto-approving rights or reviews."""
    with SessionLocal() as db:
        rows = list(db.scalars(select(Task).where(Task.raw_hash.is_(None))))
        if not rows:
            return
        for t in rows:
            raw_src = t.source or "legacy_unknown"
            t.legacy_source = t.legacy_source or raw_src
            t.raw_hash = compute_raw_hash(t.statement_md)
            t.norm_hash = compute_norm_hash(t.statement_md)
            t.answer_type = t.answer_type or infer_answer_type(t.statement_md, t.answer)
            t.family_id = t.family_id or compute_structural_family_id(t.topic_id, t.statement_md)
            t.origin = map_legacy_origin(raw_src)
            t.rights_status = "unknown"
            t.review_status = "draft"
            t.subject_review_status = "draft"
            t.editorial_review_status = "draft"
            t.audio_review_status = "draft"
            t.commercial_publish_allowed = False
            t.external_ai_allowed = False
            t.territory = "unknown"
            t.term_type = "unknown"
            if raw_src in ("generated", "generator", "internal_template") and t.is_active:
                t.publish_status = "staged"
                t.allowed_channels = list(DEFAULT_PREVIEW_CHANNELS)
            else:
                t.publish_status = "blocked"
                t.allowed_channels = []
                t.is_active = False
        db.commit()


def _initialize_bank(db):
    seed_database(db)
    db.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from app.beta import validate_beta_settings
    validate_beta_settings()
    if engine.dialect.name == "postgresql":
        with engine.connect() as lock_conn:
            lock_conn.execute(text("SELECT pg_advisory_lock(84729103)"))
            lock_conn.commit()
            try:
                Base.metadata.create_all(bind=engine)
                _apply_schema_migrations(engine)
                _backfill_legacy_tasks()
                with SessionLocal() as db:
                    _initialize_bank(db)
            finally:
                lock_conn.execute(text("SELECT pg_advisory_unlock(84729103)"))
                lock_conn.commit()
    else:
        Base.metadata.create_all(bind=engine)
        _apply_schema_migrations(engine)
        _backfill_legacy_tasks()
        with SessionLocal() as db:
            _initialize_bank(db)
    yield


app = FastAPI(
    title="без Шпор API",
    version="1.0.0",
    description="Бэкенд ИИ-школы подготовки к ЕГЭ и ОГЭ по математике и информатике",
    lifespan=lifespan,
)

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from app.security import get_optional_user


@app.middleware("http")
async def closed_beta_gate(request: Request, call_next):
    if not settings.BETA_MODE or request.method == "OPTIONS":
        return await call_next(request)
    path = request.url.path.rstrip("/")
    def deny(code=403, message="Недоступно в закрытой бете."):
        return JSONResponse({"detail": message}, status_code=code, headers={"Cache-Control": "no-store"})
    if path in ("/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"):
        return deny(404)
    if not path.startswith("/api/"):
        return await call_next(request)
    # No public content, public telemetry, OAuth, payment operations or privileged demo entry.
    if (path == "/api/auth/demo-login" or path.startswith(("/api/orders", "/api/billing", "/api/admin/finance", "/api/landing"))
            or path in ("/api/tariffs", "/api/leads", "/api/site-assistant")
            or (path.startswith("/api/auth/id/") and path != "/api/auth/id/options")):
        return deny()
    public = {"/api/beta/operations/monitor-check", "/api/health", "/api/auth/id/options", "/api/auth/login", "/api/auth/register", "/api/legal/operator", "/api/beta/password-reset"}
    if path not in public and path not in {"/api/beta/legal/terms", "/api/beta/legal/privacy", "/api/beta/legal/consent"}:
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return deny(401, "Требуется индивидуальный аккаунт закрытой беты.")
        # Synchronous DB work off the event loop.
        from starlette.concurrency import run_in_threadpool
        def resolve():
            with SessionLocal() as db:
                return get_optional_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token), db)
        user = await run_in_threadpool(resolve)
        if user is None:
            return deny(401, "Сессия недействительна или доступ отозван.")
        common = path.startswith("/api/privacy/") or path in ("/api/auth/me", "/api/profile", "/api/notifications", "/api/notifications/read", "/api/feedback", "/api/meta/version", "/api/events")
        if user.role == "parent" and not (common or path.startswith(("/api/parent/", "/api/beta/family"))):
            return deny()
        if user.role == "student" and (path.startswith("/api/admin/") or
                (path.startswith("/api/parent/") and not (request.method == "DELETE" and path.startswith("/api/parent/children/")))):
            return deny()
        if user.role == "admin" and not (common or path.startswith(("/api/admin/", "/api/beta/", "/api/content/issues")) or
                (request.method == "GET" and path.startswith(("/api/topics", "/api/tasks", "/api/practice/catalog")))):
            return deny()
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.middleware("http")
async def operational_metrics(request: Request, call_next):
    if not settings.BETA_MODE or not request.url.path.startswith('/api/'):
        return await call_next(request)
    import time
    from starlette.concurrency import run_in_threadpool
    started=time.monotonic();status=500
    try:
        response=await call_next(request);status=response.status_code
        return response
    finally:
        elapsed=time.monotonic()-started
        def record():
            from app.operations import record_http
            with SessionLocal() as db:record_http(db,status,elapsed)
        try:await run_in_threadpool(record)
        except Exception:
            import logging
            logging.getLogger('beta.operations').error('Aggregate metrics write failed; inspect database availability.')


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Total-Count",
        "X-TTS-Cache",
        "X-TTS-Voice",
        "X-TTS-Timings",
        "X-TTS-Text-Rights-Basis",
        "X-TTS-Provider-Terms",
    ],
)

# Keep administrative inventory separate from the learner-facing counter.
from fastapi import APIRouter, Depends
from app.database import get_db

public_routes = APIRouter(routes=[
    route for route in public.router.routes if route.endpoint is not public.meta_version
])

@public_routes.get("/api/meta/version")
def student_build_metadata(db=Depends(get_db)):
    info = public.meta_version(db)
    info["catalog"] = learning.practice_catalog(db)["catalog"]
    return info


for _r in (
    public_routes,
    privacy.router,
    operations.router,
    beta.router,
    auth.router,
    social.router,
    learning.router,
    exams.router,
    tutor.router,
    billing.router,
    parent.router,
    admin.router,
    content.router,
    feedback_review.router,
):
    app.include_router(_r)
