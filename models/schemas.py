from pydantic import BaseModel
from typing import Optional


class PlaceSearchRequest(BaseModel):
    type: str
    location: str
    limit: int = 10
    isNonWebsiteBusiness: bool = False


class ResearchRequest(BaseModel):
    historyId: str
    company: str
    name: str
    address: str
    rating: Optional[float] = None
    total_reviews: Optional[int] = 0
    phone: Optional[str] = None
    website: Optional[str] = None


class OutreachRequest(BaseModel):
    historyId: str
    company: str
    research: str
    place: dict


class DashboardInsightsRequest(BaseModel):
    profile: dict


class AutomationRequest(BaseModel):
    industry: str
    location: str
    limit: int = 10


class SendEmailRequest(BaseModel):
    business: dict
    emailBody: str
