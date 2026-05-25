from typing import Literal
from pydantic import BaseModel, Field


class Lead(BaseModel):
    name: str
    title: str
    company: str
    email: str
    linkedin_url: str | None = None


class Enrichment(BaseModel):
    company_summary: str
    recent_news: list[str] = Field(default_factory=list)
    role_context: str
    pain_points: list[str] = Field(default_factory=list)


class Score(BaseModel):
    fit_score: int = Field(ge=1, le=10)
    reason: str
    bucket: Literal["hot", "warm", "cold"]


class Email(BaseModel):
    subject: str
    body: str


class Result(BaseModel):
    lead: Lead
    enrichment: Enrichment | None = None
    score: Score | None = None
    email: Email | None = None
    sent: bool = False
    error: str | None = None
