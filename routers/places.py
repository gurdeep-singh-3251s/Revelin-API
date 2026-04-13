from fastapi import APIRouter, Depends, HTTPException
from firebase_auth import verify_token
from database import get_user_by_firebase_uid, check_and_consume_credit, get_pool
from services.places import search_places
from models.schemas import PlaceSearchRequest
import uuid
from datetime import datetime

router = APIRouter(prefix="/places", tags=["Places"])


@router.post("")
async def search(body: PlaceSearchRequest, token: dict = Depends(verify_token)):
    user = await get_user_by_firebase_uid(token["uid"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    allowed, reason = await check_and_consume_credit(user["id"], user["tier"], "clients", body.limit)
    if not allowed:
        raise HTTPException(status_code=429, detail=reason)

    places = await search_places(body.type, body.location, body.limit, body.isNonWebsiteBusiness)

    if not places:
        raise HTTPException(status_code=404, detail="No matching businesses found")

    # Save history
    pool = await get_pool()
    history_id = str(uuid.uuid4())
    now = datetime.utcnow()
    await pool.execute(
        """INSERT INTO "History" (id, "userId", "searchedTopic", "searchedLocation", "noOfResults", "isNonWebsite", "createdAt", "updatedAt")
           VALUES ($1, $2, $3, $4, $5, $6, $7, $8)""",
        history_id, user["id"], body.type, body.location, len(places), body.isNonWebsiteBusiness, now, now,
    )

    return {"historyId": history_id, "count": len(places), "places": places}
