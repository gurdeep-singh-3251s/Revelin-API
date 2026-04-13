from fastapi import APIRouter, Depends, HTTPException
from firebase_auth import verify_token
from database import get_user_by_firebase_uid, get_pool
from services.gemini import generate_outreach
from models.schemas import OutreachRequest
import uuid
from datetime import datetime

router = APIRouter(prefix="/outreach", tags=["Outreach"])


@router.post("")
async def outreach(body: OutreachRequest, token: dict = Depends(verify_token)):
    user = await get_user_by_firebase_uid(token["uid"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = {
        "profession": user.get("profession"),
        "skills": user.get("skills") or [],
        "categories": user.get("categories") or [],
        "companyName": user.get("companyName"),
        "city": user.get("city"),
        "country": user.get("country"),
    }

    result = await generate_outreach(
        place=body.place,
        research=body.research,
        profile=profile,
    )

    # Rolling window — max 10 per history
    pool = await get_pool()
    existing = await pool.fetch(
        'SELECT id FROM "Prompt" WHERE "historyId"=$1 ORDER BY "createdAt" ASC',
        body.historyId,
    )
    if len(existing) >= 10:
        await pool.execute('DELETE FROM "Prompt" WHERE id=$1', existing[0]["id"])

    now = datetime.utcnow()
    await pool.execute(
        'INSERT INTO "Prompt" (id, "historyId", company, prompt, "createdAt", "updatedAt") VALUES ($1,$2,$3,$4,$5,$6)',
        str(uuid.uuid4()), body.historyId, body.company, result, now, now,
    )

    return {"results": result}
