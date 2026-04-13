import asyncio
import httpx
from config import settings

TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"
DETAIL_FIELDS = (
    "name,formatted_address,international_phone_number,formatted_phone_number,"
    "website,opening_hours,rating,user_ratings_total,types,geometry,url,reviews,business_status"
)


async def fetch_place_details(client: httpx.AsyncClient, place_id: str) -> dict | None:
    resp = await client.get(DETAILS_URL, params={
        "place_id": place_id,
        "key": settings.google_maps_api_key,
        "fields": DETAIL_FIELDS,
    })
    place = resp.json().get("result")
    if not place:
        return None

    phone = place.get("international_phone_number") or place.get("formatted_phone_number")
    if not phone:
        return None

    return {
        "name": place.get("name"),
        "address": place.get("formatted_address"),
        "phone": phone,
        "website": place.get("website"),
        "rating": place.get("rating"),
        "total_reviews": place.get("user_ratings_total", 0),
        "business_status": place.get("business_status", "UNKNOWN"),
        "location": place.get("geometry", {}).get("location"),
        "types": place.get("types", []),
        "google_maps_url": place.get("url"),
        "opening_hours": place.get("opening_hours", {}).get("weekday_text", []),
        "reviews": place.get("reviews", [])[:5],
    }


async def search_places(
    business_type: str,
    location: str,
    limit: int,
    non_website_only: bool,
) -> list[dict]:
    query = f"{business_type} in {location}"
    collected: list[dict] = []
    next_page_token: str | None = None

    async with httpx.AsyncClient(timeout=30) as client:
        while len(collected) < limit:
            params: dict = {"query": query, "key": settings.google_maps_api_key}
            if next_page_token:
                params["pagetoken"] = next_page_token

            resp = await client.get(TEXT_SEARCH_URL, params=params)
            data = resp.json()

            if not data.get("results"):
                break

            # Fetch details in parallel
            tasks = [fetch_place_details(client, p["place_id"]) for p in data["results"]]
            details = await asyncio.gather(*tasks, return_exceptions=True)

            for detail in details:
                if not detail or isinstance(detail, Exception):
                    continue
                if non_website_only and detail.get("website"):
                    continue
                collected.append(detail)
                if len(collected) >= limit:
                    break

            next_page_token = data.get("next_page_token")
            if not next_page_token or len(collected) >= limit:
                break

            await asyncio.sleep(3)  # Google requires delay between pages

    return collected[:limit]
