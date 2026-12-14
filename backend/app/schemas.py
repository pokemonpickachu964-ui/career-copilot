from typing import Any, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    role: str = "jobseeker"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshIn(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    locale: str = "en"
    target_countries: list[str] = []
    target_roles: list[str] = []
    exp_years: float = 0.0


class ProfilePatch(BaseModel):
    name: Optional[str] = None
    locale: Optional[str] = None
    target_countries: Optional[list[str]] = None
    target_roles: Optional[list[str]] = None
    exp_years: Optional[float] = None


class ParsedPatch(BaseModel):
    parsed: dict[str, Any]


class JobOut(BaseModel):
    id: int
    source: str
    source_id: str
    title: str
    company: str
    location: str
    country: str
    is_remote: bool
    visa_sponsorship: bool
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    currency: str = ""
    jd_text: str = ""
    skills: list[str] = []
    min_exp_years: float = 0.0
    education: str = ""
    url: str = ""
    posted_at: Optional[str] = None
    active: bool = True


class JobCreate(BaseModel):
    title: str
    company: str = ""
    location: str = ""
    country: str = ""
    is_remote: bool = False
    visa_sponsorship: bool = False
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    currency: str = ""
    jd_text: str = ""
    skills: list[str] = []
    min_exp_years: float = 0.0
    education: str = ""
    url: str = ""


class MatchOut(BaseModel):
    id: int
    job_id: int
    match_score: float
    semantic_score: float
    skill_score: float
    exp_fit: float
    edu_fit: float
    location_fit: float
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    rank_score: float = 0.0
    job: Optional[JobOut] = None


class RoadmapIn(BaseModel):
    target_role: str


class SimulateIn(BaseModel):
    skills: list[str] = []


class ApplicationIn(BaseModel):
    job_id: int
    status: str = "saved"


class ApplicationPatch(BaseModel):
    status: str


class FeedbackIn(BaseModel):
    job_id: int
    action: str = "view"


class DemoIn(BaseModel):
    role: str = "jobseeker"
