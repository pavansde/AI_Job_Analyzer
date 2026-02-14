from datetime import datetime
from decimal import Decimal
import enum
from typing import List

from sqlalchemy import (
    Integer, String, Boolean, ForeignKey, DateTime, Text, Numeric, 
    UniqueConstraint, Enum
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy import JSON


from app.database.base import Base

class VersionStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    
    # Text content is stored encrypted (application level), mapped as Text here
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Immutable hash of normalized text
    resume_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    versions: Mapped[List["ResumeVersion"]] = relationship("ResumeVersion", back_populates="resume")

class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="RESTRICT"), nullable=False)
    
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Hash of the normalized text of this specific version
    version_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_skills_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    
    status: Mapped[VersionStatus] = mapped_column(Enum(VersionStatus), default=VersionStatus.DRAFT, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    resume: Mapped["Resume"] = relationship("Resume", back_populates="versions")

    __table_args__ = (
        # Unique(resume_id, version_number)
        UniqueConstraint('resume_id', 'version_number', name='uix_resume_version_number'),
        # Unique version_hash per resume to prevent duplicate versions of same text
        UniqueConstraint('resume_id', 'version_hash', name='uix_resume_version_hash'),
    )

class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Immutable hash
    job_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    
    structured_skills_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    resume_version_id: Mapped[int] = mapped_column(ForeignKey("resume_versions.id", ondelete="RESTRICT"), nullable=False)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"), nullable=False)
    
    eligibility_pass: Mapped[bool] = mapped_column(Boolean, nullable=False)
    
    # Scoring metrics (Decimal 5,2)
    required_match_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    optional_match_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    experience_alignment_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    final_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
