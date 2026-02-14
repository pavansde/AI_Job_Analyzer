from pydantic import BaseModel, StrictInt, StrictStr, Field
from typing import List, Optional, Any
from decimal import Decimal
from app.schemas.common import MatchResult, SkillCanonical, StrategicGapResponse

# --- Requests ---

class ResumeUploadRequest(BaseModel):
    user_id: StrictInt
    text: StrictStr = Field(min_length=50, description="Raw text content of the resume")

class JobSubmitRequest(BaseModel):
    user_id: StrictInt
    text: StrictStr = Field(min_length=50, description="Raw text content of the job description")

class MatchRequest(BaseModel):
    resume_id: StrictInt
    job_id: StrictInt

class RewriteRequest(BaseModel):
    resume_id: StrictInt
    version_id: StrictInt
    bullet_text: StrictStr = Field(min_length=10, description="The original bullet point to rewrite")
    missing_skills: List[StrictStr] = Field(min_length=1, description="List of skills to incorporate")

class ApproveRequest(BaseModel):
    resume_id: StrictInt
    version_id: StrictInt

class StrategicInsightRequest(BaseModel):
    resume_id: StrictInt
    job_id: StrictInt

class SimulationRequest(BaseModel):
    resume_id: StrictInt
    job_id: StrictInt
    skills_to_inject: List[StrictStr]

# --- Responses ---

class GenericResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None

class ResumeResponse(BaseModel):
    id: int
    resume_hash: str
    version_id: int
    status: str
    skills: List[SkillCanonical]

class JobResponse(BaseModel):
    id: int
    job_hash: str
    skills: List[SkillCanonical]

class SimulationResponse(BaseModel):
    original_score: Decimal
    simulated_score: Decimal
    score_delta: Decimal
    original_req_match: Decimal
    simulated_req_match: Decimal
    req_match_delta: Decimal
    semantic_overlap: float = 0.0

class RewriteResponse(BaseModel):
    original_bullet: str
    rewritten_bullet: str
    draft_version_id: int
    status: str
    simulation: Optional[SimulationResponse] = None

class MatchAnalysisResponse(BaseModel):
    match_result: MatchResult
    strategic_gaps: StrategicGapResponse
