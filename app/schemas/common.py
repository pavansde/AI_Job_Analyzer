from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal
from app.models.domain import VersionStatus

class SkillRaw(BaseModel):
    """
    Raw skill extracted from LLM before canonicalization.
    """
    name: str
    years: Optional[float] = None
    required: Optional[bool] = None

class SkillExtractionResponse(BaseModel):
    """
    Strict schema for validation of LLM JSON output.
    """
    skills: List[SkillRaw]

class SkillCanonical(BaseModel):
    """
    Canonical skill representation.
    """
    canonical_name: str
    years: Optional[float] = None
    required: bool

class ResumeVersionCreate(BaseModel):
    resume_id: int
    version_number: int
    version_hash: str
    full_text: str
    structured_skills: List[SkillCanonical]
    status: VersionStatus = VersionStatus.DRAFT

class JobCreate(BaseModel):
    user_id: int
    raw_text: str
    normalized_text: str
    job_hash: str
    structured_skills: List[SkillCanonical]

class GapBreakdown(BaseModel):
    """
    Semantic classification of skill gaps.
    """
    true_gaps: List[str] = []
    terminology_gaps: List[str] = []
    framework_gaps: List[str] = []

class MatchResult(BaseModel):
    resume_version_id: int
    job_id: int
    eligibility_pass: bool
    required_match_pct: Decimal
    optional_match_pct: Decimal
    experience_alignment_pct: Decimal
    final_score: Decimal
    
    # Semantic Analysis Extension (Optional / Additive)
    semantic_alignment_pct: Optional[Decimal] = None
    gap_breakdown: Optional[GapBreakdown] = None

# --- Strategic Gap Analysis ---
class StrategicGap(BaseModel):
    skill: str
    gap_type: str  # true_gap | terminology_gap | framework_gap | abstraction_gap
    confidence: str  # high | medium | low
    recommended_action: str
    suggested_section: str
    risk_level: str  # low | medium | high

class StrategicGapResponse(BaseModel):
    strategic_gaps: List[StrategicGap]
