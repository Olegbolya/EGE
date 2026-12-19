from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.generators import generate_batch_for_topic
from app.models import (
    Achievement,
    Attempt,
    BonusLedger,
    LectureCompletion,
    ParentLink,
    SpacedReview,
    Task,
    TestSubmission,
    Topic,
    TutorMessage,
    User,
    UserAchievement,
    utcnow,
)
from app.security import hash_password

TOPICS_SEED = [
    {
        "id": "math-1",
        "subject": "math",
        "exam_type": "ege",
        "title": "Квадратные уравнения и теорема Виета",
        "description": "Дискриминант без ошибок знаков, устный подбор корней по Виету, симметричные выражения и задачи с параметром.",
        "kim_number": "6",
        "mascot": "pifagor",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 25,
    },
    {
        "id": "math-2",
        "subject": "math",
        "exam_type": "ege",
        "title": "Производная и точки экстремума",
        "description": "Правила дифференцирования, смена знака производной, поиск точек максимума/минимума и значений на отрезке.",
        "kim_number": "8, 12",
        "mascot": "pifagor",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-1",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Циклы Python и ловушки range()",
        "description": "Границы range(start, stop, step), остаток % и деление //, таблицы трассировки, вложенные циклы и while.",
        "kim_number": "6, 12",
        "mascot": "bayt",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-2",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Системы счисления и перевод чисел",
        "description": "Двоичная и 16-ричная системы, подсчёт единиц, разности степеней из задания ЕГЭ №14 и проверка на Python.",
        "kim_number": "10, 14",
        "mascot": "bayt",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
]

ACHIEVEMENTS_SEED = [
    {
        "code": "welcome",
        "title": "Первый шаг без шпор",
        "description": "Зарегистрироваться на платформе и принять честный формат подготовки.",
        "icon": "rocket",
        "bonus_reward": 0,
    },
    {
        "code": "first_lecture",
        "title": "Внимательный слушатель",
        "description": "Пройти первую интерактивную лекцию с маскотом.",
        "icon": "book",
        "bonus_reward": 0,
    },
    {
        "code": "first_solve",
        "title": "Первая победа",
        "description": "Решить первую задачу самостоятельно.",
        "icon": "check",
        "bonus_reward": 0,
    },
    {
        "code": "no_hints_5",
        "title": "Своей головой",
        "description": "Решить 5 задач подряд или суммарно без подсказок.",
        "icon": "brain",
        "bonus_reward": 0,
    },
    {
        "code": "test_passed",
        "title": "Контрольная взята",
        "description": "Сдать тематическую контрольную на 70% или выше.",
        "icon": "trophy",
        "bonus_reward": 0,
    },
]


def _unlock_achievement_if_missing(db: Session, user_id: int, code: str) -> None:
    ach = db.scalar(select(Achievement).where(Achievement.code == code))
    if not ach:
        return
    exists = db.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == ach.id,
        )
    )
    if not exists:
        db.add(UserAchievement(user_id=user_id, achievement_id=ach.id))


def seed_database(db: Session) -> None:
    # 1. Topics
    for idx, tdata in enumerate(TOPICS_SEED):
        existing = db.get(Topic, tdata["id"])
        if not existing:
            db.add(Topic(**tdata))
    db.flush()

    # 2. Achievements
    for adata in ACHIEVEMENTS_SEED:
        existing = db.scalar(select(Achievement).where(Achievement.code == adata["code"]))
        if not existing:
            db.add(Achievement(**adata))
    db.flush()

    # 3. Parametric tasks (12 per topic: 5 lvl1, 4 lvl2, 3 lvl3)
    for topic_idx, tdata in enumerate(TOPICS_SEED, start=1):
        tid = tdata["id"]
        current_count = db.scalar(select(func.count(Task.id)).where(Task.topic_id == tid)) or 0
        if current_count < 12:
            counts_by_diff = {}
            for diff, target in ((1, 5), (2, 4), (3, 3)):
                existing_d = db.scalar(
                    select(func.count(Task.id)).where(Task.topic_id == tid, Task.difficulty == diff)
                ) or 0
                if existing_d < target:
                    counts_by_diff[diff] = target - existing_d
            if counts_by_diff:
                batch = generate_batch_for_topic(tid, counts=counts_by_diff, seed_prefix=100 + topic_idx)
                for item in batch:
                    db.add(Task(**item))
    db.flush()

    # 4. Demo accounts (only when ENABLE_DEMO_LOGIN=true)
    if settings.ENABLE_DEMO_LOGIN:
        demo_student = db.scalar(select(User).where(User.email == "student@demo.bezshpor.ru"))
        if not demo_student:
            demo_student = User(
                name="Артём Соколов",
                email="student@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="student",
                grade=11,
                exam_type="ege",
                subjects=["math", "inf"],
                target_score=84,
                exam_date=date.today() + timedelta(days=150),
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ARTEM1",
                invite_code="INV-ARTEM1",
                bonus_points=140,
                streak_days=4,
                last_active_date=date.today(),
                diag={"math_level": 2, "inf_level": 1, "weak_topics": ["math-2", "inf-2"]},
            )
            db.add(demo_student)
            db.flush()

            # Initial bonus ledger
            db.add_all([
                BonusLedger(user_id=demo_student.id, amount=50, reason="register", description="Бонус за регистрацию"),
                BonusLedger(user_id=demo_student.id, amount=25, reason="lecture_complete", description="Лекция: Квадратные уравнения и теорема Виета"),
                BonusLedger(user_id=demo_student.id, amount=25, reason="lecture_complete", description="Лекция: Циклы Python и ловушки range()"),
                BonusLedger(user_id=demo_student.id, amount=40, reason="test_passed", description="Контрольная: Квадратные уравнения и теорема Виета"),
            ])

            # Initial achievements
            _unlock_achievement_if_missing(db, demo_student.id, "welcome")
            _unlock_achievement_if_missing(db, demo_student.id, "first_lecture")
            _unlock_achievement_if_missing(db, demo_student.id, "first_solve")
            _unlock_achievement_if_missing(db, demo_student.id, "test_passed")

            # Completed lectures
            db.add(LectureCompletion(user_id=demo_student.id, topic_id="math-1"))
            db.add(LectureCompletion(user_id=demo_student.id, topic_id="inf-1"))

            # Sample attempts so dashboard accuracy/progress look meaningful
            m1_tasks = list(db.scalars(select(Task).where(Task.topic_id == "math-1").order_by(Task.difficulty, Task.id).limit(4)))
            i1_tasks = list(db.scalars(select(Task).where(Task.topic_id == "inf-1").order_by(Task.difficulty, Task.id).limit(3)))
            now = utcnow()
            for idx, t in enumerate(m1_tasks):
                db.add(Attempt(
                    user_id=demo_student.id,
                    task_id=t.id,
                    topic_id=t.topic_id,
                    user_answer=t.answer,
                    correct=True,
                    used_hints=0 if idx < 3 else 1,
                    created_at=now - timedelta(days=2 - min(idx, 2)),
                ))
            for idx, t in enumerate(i1_tasks):
                is_ok = idx < 2
                db.add(Attempt(
                    user_id=demo_student.id,
                    task_id=t.id,
                    topic_id=t.topic_id,
                    user_answer=t.answer if is_ok else "0",
                    correct=is_ok,
                    used_hints=0,
                    created_at=now - timedelta(days=1),
                ))

            # Sample passed test & spaced review
            db.add(TestSubmission(
                user_id=demo_student.id,
                topic_id="math-1",
                correct_count=7,
                total=9,
                score_pct=78,
                passed=True,
                details=[],
                created_at=now - timedelta(days=2),
            ))
            db.add(SpacedReview(
                user_id=demo_student.id,
                topic_id="math-1",
                stage=1,
                interval_days=3,
                next_review_at=now + timedelta(days=1),
                last_score_pct=78,
            ))

            # Welcome tutor messages
            db.add(TutorMessage(
                user_id=demo_student.id,
                subject="math",
                role="assistant",
                mascot="pifagor",
                content="Мяу, Артём! Ты отлично сдал «Квадратные уравнения» на 78%. Сегодня предлагаю закрепить знаки производной — готов?",
                topic_id="math-2",
            ))
            db.add(TutorMessage(
                user_id=demo_student.id,
                subject="inf",
                role="assistant",
                mascot="bayt",
                content="Привет! Помни главную ловушку Python: правая граница range() не включается. Скидывай задачу или код — проверим вместе!",
                topic_id="inf-1",
            ))

        demo_parent = db.scalar(select(User).where(User.email == "parent@demo.bezshpor.ru"))
        if not demo_parent:
            demo_parent = User(
                name="Елена Соколова",
                email="parent@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="parent",
                grade=None,
                exam_type="ege",
                subjects=["math", "inf"],
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ELENA1",
                invite_code="INV-ELENA1",
                bonus_points=0,
            )
            db.add(demo_parent)
            db.flush()

        if demo_student and demo_parent:
            link_exists = db.scalar(
                select(ParentLink).where(
                    ParentLink.parent_id == demo_parent.id,
                    ParentLink.child_id == demo_student.id,
                )
            )
            if not link_exists:
                db.add(ParentLink(parent_id=demo_parent.id, child_id=demo_student.id))

        demo_admin = db.scalar(select(User).where(User.email == "admin@demo.bezshpor.ru"))
        if not demo_admin:
            demo_admin = User(
                name="Администратор без Шпор",
                email="admin@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="admin",
                grade=None,
                exam_type="ege",
                subjects=["math", "inf"],
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ADMIN1",
                invite_code="INV-ADMIN1",
                bonus_points=0,
            )
            db.add(demo_admin)

    db.commit()
