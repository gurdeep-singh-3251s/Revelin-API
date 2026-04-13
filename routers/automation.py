from fastapi import APIRouter, Depends, HTTPException
from firebase_auth import verify_token
from database import get_user_by_firebase_uid, check_and_consume_credit, get_pool
from services.places import search_places
from services.gemini import generate_outreach, generate
from services.email import send_email, extract_email_from_website
from models.schemas import AutomationRequest
import uuid
from datetime import datetime

router = APIRouter(prefix="/automation", tags=["Automation"])

TIER_AUTOMATION = {"ULTIMATE"}


@router.post("/run")
async def run_automation(body: AutomationRequest, token: dict = Depends(verify_token)):
    user = await get_user_by_firebase_uid(token["uid"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user["tier"] not in TIER_AUTOMATION:
        raise HTTPException(status_code=403, detail="Automation requires Ultimate tier")

    allowed, reason = await check_and_consume_credit(user["id"], user["tier"], "clients", body.limit)
    if not allowed:
        raise HTTPException(status_code=429, detail=reason)

    places = await search_places(body.industry, body.location, body.limit, False)
    if not places:
        raise HTTPException(status_code=404, detail="No businesses found")

    # Save history
    pool = await get_pool()
    history_id = str(uuid.uuid4())
    now = datetime.utcnow()
    await pool.execute(
        """INSERT INTO "History" (id, "userId", "searchedTopic", "searchedLocation", "noOfResults", "isNonWebsite", "createdAt", "updatedAt")
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8)""",
        history_id, user["id"], body.industry, body.location, len(places), False, now, now,
    )

    profile = {
        "profession": user.get("profession"),
        "skills": user.get("skills") or [],
        "categories": user.get("categories") or [],
        "companyName": user.get("companyName"),
        "city": user.get("city"),
        "country": user.get("country"),
    }

    results = []

    for place in places:
        target_email = extract_email_from_website(place.get("website"))

        # Generate outreach
        outreach_prompt = f"""Write a short cold outreach email (150 words max) from a {profile.get("profession", "professional")} to {place["name"]}.
Skills: {", ".join(profile.get("skills") or [])}
Their pain point: {"improve their online presence" if place.get("website") else "they have no website — offer to build one"}
CTA: Schedule a quick 15-min call
Sound human, not salesy. Output only the email."""

        email_body = await generate(outreach_prompt)

        # Save prompt
        existing = await pool.fetch(
            'SELECT id FROM "Prompt" WHERE "historyId"=$1 ORDER BY "createdAt" ASC', history_id
        )
        if len(existing) >= 10:
            await pool.execute('DELETE FROM "Prompt" WHERE id=$1', existing[0]["id"])
        await pool.execute(
            'INSERT INTO "Prompt" (id, "historyId", company, prompt, "createdAt", "updatedAt") VALUES ($1,$2,$3,$4,$5,$6)',
            str(uuid.uuid4()), history_id, place["name"], email_body, datetime.utcnow(), datetime.utcnow(),
        )

        if not target_email:
            results.append({"business": place["name"], "status": "no_email", "email": None})
            continue

        sent = await send_email(
            to=target_email,
            subject=f"Quick question about {place['name']}",
            body=email_body,
            sender_name=profile.get("companyName") or user["name"],
        )

        results.append({
            "business": place["name"],
            "email": target_email,
            "status": "sent" if sent else "failed",
        })

    return {"historyId": history_id, "total": len(results), "results": results}
