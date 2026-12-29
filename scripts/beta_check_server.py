"""Run inside the private API container, with the public release disabled."""
import secrets

import httpx
from sqlalchemy import func, select

from app import models as m
from app.beta import cohort, make_family_code
from app.config import settings
from app.database import SessionLocal
from app.security import hash_password

if not settings.BETA_MODE or settings.BETA_LOCAL_TEST or settings.BETA_RELEASE_READY:
    raise RuntimeError("Private pre-release only")

login = "owner@beta.invalid"
with SessionLocal() as db:
    count = lambda model: select(func.count()).select_from(model)
    if db.scalar(count(m.Topic)) != 52:
        raise RuntimeError("Incomplete topic catalog")
    if db.scalar(count(m.Task)) < 1560:
        raise RuntimeError("Practice and control tasks missing")
    if db.scalar(count(m.ContentItem).where(m.ContentItem.kind == "lecture_seg")) < 484:
        raise RuntimeError("Lecture segments missing")
    owner = db.scalar(select(m.User).where(m.User.is_owner.is_(True), m.User.beta_cohort == cohort()))
    if owner:
        if not owner.is_active or owner.role != "admin":
            raise RuntimeError("Check existing owner status")
        print("Existing owner preserved")
    else:
        # Temporary password exists in memory only. First access requires interactive SSH setup.
        password = secrets.token_urlsafe(36)
        owner = m.User(name="Владелец", email=login, role="admin", is_owner=True,
                       password_hash=hash_password(password), beta_cohort=cohort(),
                       consent_pdn=False, offer_accepted=False, parent_stats_enabled=False,
                       referral_code=make_family_code(), invite_code=make_family_code())
        db.add(owner)
        db.commit()
        try:
            with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as client:
                result = client.post("/api/auth/login", json={"email": login, "password": password})
                result.raise_for_status()
                headers = {"Authorization": "Bearer " + result.json()["token"]}
                client.get("/api/beta/accounts", headers=headers).raise_for_status()
        finally:
            owner.password_hash = hash_password(secrets.token_urlsafe(48))
            owner.session_version += 1
            db.commit()
        with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as check:
            if check.get("/api/beta/accounts", headers=headers).status_code != 401:
                raise RuntimeError("Temporary session was not revoked")
        print("Owner login and session revocation verified")
