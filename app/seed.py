"""Reference-data seeding (FRONTEND.md §7).

────────────────────────────────────────────────────────────────────────────
HOW TO PLUG IN THE REAL DATA FROM ``lib/mock-data.ts``:
Replace the ``CATEGORIES`` / ``PROBLEMS`` / ``EXPERTS`` lists below with the
exact objects from the frontend. Keep the field names identical — they map 1:1
to the ORM columns and to the JSON the frontend already reads.

  • Category : id, label, icon, color, borderColor, description
  • Problem  : id, category, title, description, icon, ai_can_answer, ai_answer?
  • Expert   : id, name, category, categoryLabel, specializations[], experience_years,
               hourly_rate, rating, completed_deals, bio, avatar, is_verified,
               response_time, cases[], reviews[]
    (expert ``user_id`` defaults to ``id`` and is the JWT subject used to log in
     as that expert; ``reviews_count`` defaults to ``len(reviews)``)

The values below are realistic placeholders so the API, tests and Swagger work
out of the box. They are NOT the production dataset.
────────────────────────────────────────────────────────────────────────────
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Category, Expert, Problem, User

# Seed admin (manual expert verification). Override via env if needed.
ADMIN_EMAIL = "admin@halyk.kz"
ADMIN_PASSWORD = "pass123123"  # noqa: S105 — MVP seed credential, documented
# Login password shared by every seeded demo expert (exp-1 … exp-6). Documented in
# README. Real experts register their own password via POST /auth/register.
EXPERT_DEMO_PASSWORD = "expert123"  # noqa: S105 — MVP seed credential, documented

CATEGORIES: list[dict[str, Any]] = [
    {
        "id": "accountant",
        "label": "Бухгалтеры",
        "icon": "calculator",
        "color": "#0F62FE",
        "borderColor": "#A6C8FF",
        "description": "Учёт, первичные документы, закрытие периодов и отчётность.",
    },
    {
        "id": "tax",
        "label": "Налоговые консультанты",
        "icon": "receipt",
        "color": "#1192E8",
        "borderColor": "#A6E1FF",
        "description": "Налоговая отчётность, проверки, оптимизация и консультации.",
    },
    {
        "id": "lawyer",
        "label": "Юристы",
        "icon": "scale",
        "color": "#24A148",
        "borderColor": "#A7F0BA",
        "description": "Договоры, претензии, корпоративные и регистрационные вопросы.",
    },
    {
        "id": "advocate",
        "label": "Адвокаты",
        "icon": "gavel",
        "color": "#DA1E28",
        "borderColor": "#FFB3B8",
        "description": "Судебная защита, уголовные и сложные гражданские дела.",
    },
]

PROBLEMS: list[dict[str, Any]] = [
    {
        "id": "acc-1",
        "category": "accountant",
        "title": "Восстановление учёта",
        "description": "Проверка проводок, первички и сверок за период.",
        "icon": "folder",
        "ai_can_answer": False,
    },
    {
        "id": "acc-2",
        "category": "accountant",
        "title": "Сдача отчётности ТОО",
        "description": "Подготовка и сдача периодической отчётности для ТОО.",
        "icon": "file",
        "ai_can_answer": True,
        "ai_answer": (
            "Для ТОО на общеустановленном режиме основная отчётность — это форма 100.00 "
            "(КПН) по итогам года и квартальные расчёты. Сроки и состав зависят от режима "
            "налогообложения и наличия сотрудников. Проверьте режим в кабинете налогоплательщика."
        ),
    },
    {
        "id": "tax-1",
        "category": "tax",
        "title": "Налоговая отчётность ИП",
        "description": "Подготовка, проверка и сдача налоговой отчётности ИП.",
        "icon": "chart",
        "ai_can_answer": True,
        "ai_answer": (
            "ИП по упрощёнке сдаёт форму 910.00 раз в полугодие. Налог — 3% от дохода, "
            "делится на ИПН и соцналог. Не забудьте про обязательные пенсионные и соц. "
            "отчисления за себя."
        ),
    },
    {
        "id": "tax-2",
        "category": "tax",
        "title": "Сопровождение налоговой проверки",
        "description": "Ответы на уведомления и защита позиции бизнеса.",
        "icon": "shield",
        "ai_can_answer": False,
    },
    {
        "id": "law-1",
        "category": "lawyer",
        "title": "Проверка договора",
        "description": "Анализ рисков, правок и обязательств по договору.",
        "icon": "doc",
        "ai_can_answer": False,
    },
    {
        "id": "law-2",
        "category": "lawyer",
        "title": "Регистрация ТОО",
        "description": "Подготовка документов и регистрация юридического лица.",
        "icon": "building",
        "ai_can_answer": True,
        "ai_answer": (
            "Регистрация ТОО в Казахстане возможна онлайн через eGov за 1 рабочий день при "
            "наличии ЭЦП. Понадобятся устав (или типовой устав), решение об учреждении и "
            "сведения об учредителях."
        ),
    },
    {
        "id": "adv-1",
        "category": "advocate",
        "title": "Защита в суде",
        "description": "Представление интересов в судебном споре.",
        "icon": "gavel",
        "ai_can_answer": False,
    },
]

EXPERTS: list[dict[str, Any]] = [
    {
        "id": "exp-1",
        "name": "Марат Ким",
        "category": "accountant",
        "categoryLabel": "Бухгалтер",
        "specializations": ["Учёт ТОО", "Закрытие периодов", "Отчётность"],
        "experience_years": 9,
        "hourly_rate": 24000,
        "rating": 4.8,
        "completed_deals": 64,
        "bio": "Восстанавливаю учёт, закрываю кварталы и готовлю отчётность.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Marat",
        "is_verified": True,
        "response_time": "~1 час",
        "cases": ["Восстановил учёт ТОО за 2 года", "Закрыл 12 кварталов без штрафов"],
        "reviews": [{"author": "Клиент", "rating": 5, "text": "Быстро и аккуратно."}],
    },
    {
        "id": "exp-2",
        "name": "Динара Ахметова",
        "category": "tax",
        "categoryLabel": "Налоговый консультант",
        "specializations": ["ИП и ТОО", "Камеральный контроль", "Проверки"],
        "experience_years": 12,
        "hourly_rate": 32000,
        "rating": 5.0,
        "completed_deals": 97,
        "bio": "Помогаю с налоговой отчётностью, камеральным контролем и проверками.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Dinara",
        "is_verified": True,
        "response_time": "~30 минут",
        "cases": ["Отбила доначисление 4 млн ₸", "Сопроводила 30+ проверок"],
        "reviews": [{"author": "ИП Сергей", "rating": 5, "text": "Спасла от штрафа."}],
    },
    {
        "id": "exp-3",
        "name": "Ерлан Оспанов",
        "category": "tax",
        "categoryLabel": "Налоговый консультант",
        "specializations": ["Налоговые проверки", "Уведомления"],
        "experience_years": 7,
        "hourly_rate": 30000,
        "rating": 4.7,
        "completed_deals": 53,
        "bio": "Готовлю ответы на уведомления и защищаю позицию бизнеса.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Erlan",
        "is_verified": True,
        "response_time": "~2 часа",
        "cases": ["Снял риск по 20+ уведомлениям"],
        "reviews": [],
    },
    {
        "id": "exp-4",
        "name": "Айдана Сулейменова",
        "category": "lawyer",
        "categoryLabel": "Юрист",
        "specializations": ["Договоры", "Претензии", "Регистрация бизнеса"],
        "experience_years": 10,
        "hourly_rate": 28000,
        "rating": 4.9,
        "completed_deals": 81,
        "bio": "Проверяю договоры, готовлю претензии и сопровождаю сделки.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Aidana",
        "is_verified": True,
        "response_time": "~1 час",
        "cases": ["Сопроводила 50+ сделок", "Зарегистрировала 30 ТОО"],
        "reviews": [{"author": "ТОО Альфа", "rating": 5, "text": "Чёткие правки по договору."}],
    },
    {
        "id": "exp-5",
        "name": "Нурлан Жумабеков",
        "category": "lawyer",
        "categoryLabel": "Юрист",
        "specializations": ["Корпоративное право", "Споры", "Договоры"],
        "experience_years": 14,
        "hourly_rate": 35000,
        "rating": 4.85,
        "completed_deals": 120,
        "bio": "Корпоративный юрист, веду сложные сделки и досудебные споры.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Nurlan",
        "is_verified": True,
        "response_time": "~40 минут",
        "cases": ["Сопроводил сделку M&A на 200 млн ₸", "Выиграл 15 досудебных споров"],
        "reviews": [{"author": "ТОО Бета", "rating": 5, "text": "Профессионал высокого уровня."}],
    },
    {
        "id": "exp-6",
        "name": "Гульмира Темирова",
        "category": "advocate",
        "categoryLabel": "Адвокат",
        "specializations": ["Судебная защита", "Гражданские дела"],
        "experience_years": 16,
        "hourly_rate": 45000,
        "rating": 4.95,
        "completed_deals": 73,
        "bio": "Адвокат с практикой в судах всех инстанций.",
        "avatar": "https://api.dicebear.com/7.x/initials/svg?seed=Gulmira",
        "is_verified": True,
        "response_time": "~3 часа",
        "cases": ["Выиграла 40+ судебных дел"],
        "reviews": [{"author": "Клиент", "rating": 5, "text": "Отстояла мои интересы в суде."}],
    },
]


def _rename(row: dict[str, Any], mapping: dict[str, str]) -> dict[str, Any]:
    """Map frontend (camelCase) keys to ORM column names, keeping the rest as-is."""
    return {mapping.get(key, key): value for key, value in row.items()}


def _seed_admin(db: Session) -> None:
    """Create the seed admin user if missing (idempotent)."""
    if db.get(User, ADMIN_EMAIL) is not None:
        return
    db.add(
        User(
            id=ADMIN_EMAIL,
            display_name="Администратор Halyk",
            role="admin",
            password_hash=hash_password(ADMIN_PASSWORD),
        )
    )
    db.commit()


def _seed_expert_users(db: Session) -> None:
    """Ensure every expert has a matching login ``User`` (idempotent).

    Full registration means an expert can only log in if a ``User`` row with a
    password exists. Seeded demo experts get one with ``EXPERT_DEMO_PASSWORD`` and
    role ``expert``/``client`` mirroring their verification. Runs on every startup
    so pre-existing databases (experts seeded before this change) are reconciled."""
    created = False
    for expert in db.scalars(select(Expert)):
        if db.get(User, expert.user_id) is not None:
            continue
        db.add(
            User(
                id=expert.user_id,
                display_name=expert.name,
                role="expert" if expert.is_verified else "client",
                password_hash=hash_password(EXPERT_DEMO_PASSWORD),
            )
        )
        created = True
    if created:
        db.commit()


def seed_database(db: Session) -> None:
    """Insert reference data + admin once, then reconcile expert login users."""
    _seed_admin(db)

    if db.scalar(select(Category).limit(1)) is None:
        db.add_all(
            Category(**_rename(row, {"borderColor": "border_color"})) for row in CATEGORIES
        )
        db.flush()

        db.add_all(Problem(**_rename(row, {"category": "category_id"})) for row in PROBLEMS)

        for row in EXPERTS:
            data = _rename(row, {"categoryLabel": "category_label"})
            data.setdefault("user_id", data["id"])
            data.setdefault("reviews_count", len(data.get("reviews", [])))
            db.add(Expert(**data))

        db.commit()

    _seed_expert_users(db)
