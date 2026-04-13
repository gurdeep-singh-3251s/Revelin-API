import asyncpg
from config import settings

_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(settings.database_url, min_size=2, max_size=10)
    return _pool


async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


async def get_user_by_firebase_uid(uid: str) -> dict | None:
    pool = await get_pool()
    row = await pool.fetchrow(
        """
        SELECT u.id, u.email, u.name, u.role, u.tier, u."onboardingDone",
               u."avatarUrl",
               p.profession, p.categories, p.skills, p."companyName",
               p.country, p.city, p."currentMonthlyEarning",
               p."targetMonthlyEarning", p.currency,
               p."currentSituation", p."targetPlan", p."biggestChallenge",
               c."clientsUsed", c."researchUsed", c."weekStartDate"
        FROM "User" u
        LEFT JOIN "UserProfile" p ON p."userId" = u.id
        LEFT JOIN "UserCredits" c ON c."userId" = u.id
        WHERE u."firebaseUid" = $1
        """,
        uid,
    )
    return dict(row) if row else None


async def check_and_consume_credit(
    user_id: str, tier: str, credit_type: str, amount: int = 1
) -> tuple[bool, str]:
    from datetime import datetime, timedelta

    LIMITS = {
        "FREE":     {"clients": 100,      "research": 25},
        "PREMIUM":  {"clients": None,     "research": 300},
        "ULTIMATE": {"clients": None,     "research": None},
    }

    pool = await get_pool()

    row = await pool.fetchrow('SELECT * FROM "UserCredits" WHERE "userId" = $1', user_id)

    if not row:
        await pool.execute(
            'INSERT INTO "UserCredits" ("id", "userId", "clientsUsed", "researchUsed", "weekStartDate", "createdAt", "updatedAt") '
            "VALUES (gen_random_uuid()::text, $1, 0, 0, NOW(), NOW(), NOW())",
            user_id,
        )
        row = await pool.fetchrow('SELECT * FROM "UserCredits" WHERE "userId" = $1', user_id)

    # Reset if new week
    week_start = row["weekStartDate"]
    if datetime.utcnow() - week_start.replace(tzinfo=None) >= timedelta(days=7):
        await pool.execute(
            'UPDATE "UserCredits" SET "clientsUsed"=0, "researchUsed"=0, "weekStartDate"=NOW(), "updatedAt"=NOW() WHERE "userId"=$1',
            user_id,
        )
        row = await pool.fetchrow('SELECT * FROM "UserCredits" WHERE "userId" = $1', user_id)

    limit = LIMITS.get(tier, LIMITS["FREE"]).get(credit_type)
    used = row["clientsUsed"] if credit_type == "clients" else row["researchUsed"]

    if limit is not None and used + amount > limit:
        return False, f"Weekly {credit_type} limit of {limit} reached"

    col = '"clientsUsed"' if credit_type == "clients" else '"researchUsed"'
    await pool.execute(
        f'UPDATE "UserCredits" SET {col} = {col} + $1, "updatedAt"=NOW() WHERE "userId"=$2',
        amount, user_id,
    )
    return True, ""
