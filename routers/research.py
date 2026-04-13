from fastapi import APIRouter, Depends, HTTPException
from firebase_auth import verify_token
from database import get_user_by_firebase_uid, check_and_consume_credit, get_pool
from services.research import research_business
from models.schemas import ResearchRequest
import uuid
from datetime import datetime

router = APIRouter(prefix="/research", tags=["Research"])


@router.post("")
async def research(body: ResearchRequest, token: dict = Depends(verify_token)):
    user = await get_user_by_firebase_uid(token["uid"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    allowed, reason = await check_and_consume_credit(user["id"], user["tier"], "research", 1)
    if not allowed:
        raise HTTPException(status_code=429, detail=reason)

    result = await research_business(
        name=body.name,
        address=body.address,
        rating=body.rating,
        total_reviews=body.total_reviews or 0,
        phone=body.phone,
        website=body.website,
    )

    # Rolling window — max 10 per history
    pool = await get_pool()
    existing = await pool.fetch(
        'SELECT id FROM "Research" WHERE "historyId"=$1 ORDER BY "createdAt" ASC',
        body.historyId,
    )
    if len(existing) >= 10:
        await pool.execute('DELETE FROM "Research" WHERE id=$1', existing[0]["id"])

    now = datetime.utcnow()
    await pool.execute(
        'INSERT INTO "Research" (id, "historyId", company, research, "createdAt", "updatedAt") VALUES ($1,$2,$3,$4,$5,$6)',
        str(uuid.uuid4()), body.historyId, body.company, result, now, now,
    )

    return {"researchresult": result}
