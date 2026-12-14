from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.db import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    email = Column(String(320), unique=True, nullable=False, index=True)
    password_hash = Column(String(512), nullable=False)
    role = Column(String(20), default="jobseeker")
    locale = Column(String(10), default="en")
    target_countries = Column(JSON, default=list)
    target_roles = Column(JSON, default=list)
    exp_years = Column(Float, default=0.0)
    created_at = Column(DateTime, server_default=func.now())
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    matches = relationship("Match", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    roadmaps = relationship("Roadmap", back_populates="user", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(500), default="")
    parsed_json = Column(JSON, default=dict)
    ats_score = Column(Float, default=0.0)
    sub_scores = Column(JSON, default=dict)
    uploaded_at = Column(DateTime, server_default=func.now())
    user = relationship("User", back_populates="resumes")


class Skill(Base):
    __tablename__ = "skills"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    category = Column(String(80), default="general")
    aliases = Column(JSON, default=list)
    related = Column(JSON, default=list)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_job_source"),)
    id = Column(Integer, primary_key=True)
    source = Column(String(60), default="seed")
    source_id = Column(String(200), default="")
    title = Column(String(300), nullable=False)
    company = Column(String(300), default="")
    location = Column(String(200), default="")
    country = Column(String(100), default="")
    is_remote = Column(Boolean, default=False)
    visa_sponsorship = Column(Boolean, default=False)
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    currency = Column(String(10), default="")
    jd_text = Column(Text, default="")
    skills = Column(JSON, default=list)
    min_exp_years = Column(Float, default=0.0)
    education = Column(String(120), default="")
    url = Column(String(1000), default="")
    posted_at = Column(DateTime, nullable=True)
    active = Column(Boolean, default=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    matches = relationship("Match", back_populates="job", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("user_id", "job_id", name="uq_match"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    semantic_score = Column(Float, default=0.0)
    skill_score = Column(Float, default=0.0)
    exp_fit = Column(Float, default=0.0)
    edu_fit = Column(Float, default=0.0)
    location_fit = Column(Float, default=0.0)
    match_score = Column(Float, default=0.0)
    matched_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    user = relationship("User", back_populates="matches")
    job = relationship("Job", back_populates="matches")


class Roadmap(Base):
    __tablename__ = "roadmaps"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_role = Column(String(200), default="")
    missing_skills = Column(JSON, default=list)
    plan_json = Column(JSON, default=dict)
    llm_provider = Column(String(60), default="template")
    created_at = Column(DateTime, server_default=func.now())
    user = relationship("User", back_populates="roadmaps")


class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    status = Column(String(30), default="saved")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    user = relationship("User", back_populates="applications")
    job = relationship("Job", back_populates="applications")


class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    action = Column(String(30), default="view")
    created_at = Column(DateTime, server_default=func.now())
    user = relationship("User", back_populates="feedback")
