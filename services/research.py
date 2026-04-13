import httpx
from config import settings


async def research_business(
    name: str,
    address: str,
    rating: float | None,
    total_reviews: int,
    phone: str | None,
    website: str | None,
) -> str:
    prompt = f"""Conduct a complete digital presence audit for:
Business: {name}
Address: {address}
Rating: {rating}/5 ({total_reviews} reviews)
Phone: {phone or "N/A"}
Website: {website or "None"}

Cover:
1. Social media presence (all platforms, follower counts, engagement)
2. Website audit (if exists: tech stack, UI/UX score, SEO) OR website build plan (if no website)
3. Business health indicators from reviews
4. Key pain points and opportunities
5. Recommendations

Format as clean markdown with headers."""

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.perplexity.ai/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.perplexity_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "sonar",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
