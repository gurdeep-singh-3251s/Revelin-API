import google.generativeai as genai
from config import settings

genai.configure(api_key=settings.gemini_api_key)
_model = genai.GenerativeModel("gemini-2.5-flash-lite-preview-06-17")


async def generate(prompt: str) -> str:
    response = await _model.generate_content_async(prompt)
    return response.text


async def generate_outreach(place: dict, research: str, profile: dict) -> str:
    prompt = f"""Write a personalized cold outreach email from a {profile.get("profession", "professional")} to a potential client.

SENDER (Me):
- Profession: {profile.get("profession")}
- Skills: {", ".join(profile.get("skills") or [])}
- Categories: {", ".join(profile.get("categories") or [])}
- Company: {profile.get("companyName") or "Freelancer"}
- Location: {profile.get("city")}, {profile.get("country")}

TARGET BUSINESS:
- Name: {place.get("name")}
- Address: {place.get("address")}
- Rating: {place.get("rating")}/5 ({place.get("total_reviews")} reviews)
- Has website: {"Yes — " + place["website"] if place.get("website") else "No"}
- Phone: {place.get("phone")}

RESEARCH CONTEXT:
{research[:1000]}

Write a short (150-200 word), personalized, non-salesy cold email that:
1. References something specific about their business
2. Identifies one clear pain point they likely have
3. Explains how I can solve it based on my skills
4. Has a clear, low-friction CTA
5. Sounds human, not like a template

Output ONLY the email, no explanation."""

    return await generate(prompt)


async def generate_dashboard_insights(profile: dict) -> dict:
    context = f"""
Profession: {profile.get("profession")}
Skills: {", ".join(profile.get("skills") or [])}
Categories: {", ".join(profile.get("categories") or [])}
Location: {profile.get("city")}, {profile.get("country")}
Company size: {profile.get("companySize") or "Solo"}
Current monthly earning: {profile.get("currency")} {profile.get("currentMonthlyEarning") or "unknown"}
Target monthly earning: {profile.get("currency")} {profile.get("targetMonthlyEarning") or "unknown"}
Current situation: {profile.get("currentSituation") or "not provided"}
Target plan: {profile.get("targetPlan") or "not provided"}
Biggest challenge: {profile.get("biggestChallenge") or "not provided"}
""".strip()

    import asyncio

    locations_prompt = f"Based on this profile, identify top 5-7 geographic locations where they are most likely to find clients. For each, estimate client count and explain why.\n\n{context}\n\nFormat as markdown with location names as headers."
    clients_prompt = f"Based on this profile, list top 10-15 types of businesses who most need their services. For each, explain the pain point and why this person is a perfect fit.\n\n{context}\n\nFormat as markdown list."
    advanced_prompt = f"Based on this profile, provide 3-5 advanced strategic insights: pricing strategy, outreach approach, niche positioning, one unconventional tactic.\n\n{context}\n\nFormat as markdown with clear section headers."

    locations, clients, advanced = await asyncio.gather(
        generate(locations_prompt),
        generate(clients_prompt),
        generate(advanced_prompt),
    )

    return {"locations": locations, "clients": clients, "advanced": advanced}
