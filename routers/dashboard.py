from fastapi import APIRouter, Depends, HTTPException
from firebase_auth import verify_token
from database import get_user_by_firebase_uid
from services.gemini import generate_dashboard_insights
from models.schemas import DashboardInsightsRequest

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.post("/insights")
async def insights(body: DashboardInsightsRequest, token: dict = Depends(verify_token)):
    user = await get_user_by_firebase_uid(token["uid"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await generate_dashboard_insights(body.profile)
    return result
