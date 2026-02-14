import logging
from typing import Tuple
from sqlalchemy.orm import Session

from app.repositories.resume_repo import ResumeRepository
from app.repositories.job_repo import JobRepository
from app.repositories.match_repo import MatchRepository
from app.services.normalization_service import NormalizationService
from app.services.llm_service import LLMService
from app.services.matching_service import MatchingService
from app.services.version_manager import VersionManager
from app.services.rewrite_service import RewriteService
from app.services.skill_grouping_service import SkillGroupingService
from app.services.semantic_analysis_service import SemanticAnalysisService
from app.services.strategic_gap_service import StrategicGapService
from app.services.strategic_action_service import StrategicActionService
from app.services.skill_ontology import SKILL_ONTOLOGY
from app.models.domain import Resume, ResumeVersion, Job, Match, VersionStatus
from app.core.security import compute_hash, encrypt_text, decrypt_text
from app.schemas.common import SkillCanonical, MatchResult, StrategicGapResponse
from app.schemas.api_models import SimulationResponse

logger = logging.getLogger(__name__)


class WorkflowService:
    def __init__(self, db: Session):
        self.db = db
        self.resume_repo = ResumeRepository(db)
        self.job_repo = JobRepository(db)
        self.match_repo = MatchRepository(db)
        self.version_manager = VersionManager(db)

    async def process_resume_upload(self, user_id: int, raw_text: str):
        logger.info(f"Processing resume upload for user {user_id}")
        # 1. Normalize
        normalized_text = NormalizationService.normalize(raw_text)
        if not normalized_text:
            raise ValueError("Empty text after normalization")

        # 2. Hash
        r_hash = compute_hash(normalized_text)

        # 3. Check Existence
        existing_resume = self.resume_repo.get_resume_by_hash(r_hash)
        if existing_resume:
            logger.info(f"Resume {existing_resume.id} already exists (Hash: {r_hash})")
            # Reuse logic: Get approved version skills
            approved_v = self.resume_repo.get_approved_version(existing_resume.id)
            if not approved_v:
                # Fallback to latest if no approved (edge case recovery)
                approved_v = self.resume_repo.get_latest_version(existing_resume.id)

            skills = []
            if approved_v and approved_v.structured_skills_json:
                skills = [
                    SkillCanonical(**s)
                    for s in approved_v.structured_skills_json.get("skills", [])
                ]

            return existing_resume, approved_v, skills

        # 4. New Resume Flow
        logger.info("Creating new resume record")
        # Extract Skills (Async) - Source Type: RESUME
        canonical_skills = await LLMService.extract_and_canonicalize(
            normalized_text, source_type="resume"
        )

        # Create Resume
        new_resume = Resume(
            user_id=user_id,
            raw_text=encrypt_text(raw_text),
            normalized_text=normalized_text,
            resume_hash=r_hash,
        )
        saved_resume = self.resume_repo.create_resume(new_resume)

        # Create Initial Version (Approved by default for upload per implicit flow)
        structured_skills = {"skills": [s.model_dump() for s in canonical_skills]}

        # Encrypt full text for version
        encrypted_full_text = encrypt_text(normalized_text)

        version_1 = ResumeVersion(
            resume_id=saved_resume.id,
            version_number=1,
            version_hash=r_hash,  # Same hash for v1
            full_text=encrypted_full_text,
            structured_skills_json=structured_skills,
            status=VersionStatus.APPROVED,
        )

        saved_version = self.resume_repo.create_version(version_1)

        return saved_resume, saved_version, canonical_skills

    async def process_job_submission(self, user_id: int, raw_text: str):
        logger.info(f"Processing job submission for user {user_id}")
        # 1. Normalize
        normalized_text = NormalizationService.normalize(raw_text)
        if not normalized_text:
            raise ValueError("Empty text after normalization")

        # 2. Hash
        j_hash = compute_hash(normalized_text)

        # 3. Check Existence
        existing_job = self.job_repo.get_job_by_hash(j_hash)
        if existing_job:
            logger.info(f"Job {existing_job.id} already exists")
            skills = [
                SkillCanonical(**s)
                for s in existing_job.structured_skills_json.get("skills", [])
            ]
            return existing_job, skills

        # 4. New Job Flow
        logger.info("Creating new job record")
        # Extract Skills (Async) - Source Type: JOB
        canonical_skills = await LLMService.extract_and_canonicalize(
            normalized_text, source_type="job"
        )
        structured_skills = {"skills": [s.model_dump() for s in canonical_skills]}

        new_job = Job(
            user_id=user_id,
            raw_text=encrypt_text(raw_text),
            normalized_text=normalized_text,
            job_hash=j_hash,
            structured_skills_json=structured_skills,
        )
        saved_job = self.job_repo.create_job(new_job)

        return saved_job, canonical_skills

    def process_match(
        self, resume_id: int, job_id: int
    ) -> Tuple[MatchResult, StrategicGapResponse]:
        logger.info(f"Calculating match for Resume {resume_id} vs Job {job_id}")

        # 1. Get Approved Resume Version
        resume_v = self.resume_repo.get_approved_version(resume_id)
        if not resume_v:
            raise ValueError("No approved resume version found")

        # 2. Get Job
        job = self.job_repo.get_job_by_id(job_id)
        if not job:
            raise ValueError("Job not found")

        # 3. Parse Skills
        r_skills_raw = [
            SkillCanonical(**s)
            for s in resume_v.structured_skills_json.get("skills", [])
        ]
        j_skills_raw = [
            SkillCanonical(**s) for s in job.structured_skills_json.get("skills", [])
        ]

        # 3.5 Group Skills (Deterministic Collapse)
        r_skills = SkillGroupingService.collapse(r_skills_raw)
        j_skills = SkillGroupingService.collapse(j_skills_raw)

        # 4. Run Deterministic Match
        result = MatchingService.calculate_match(
            resume_version_id=resume_v.id,
            job_id=job.id,
            resume_skills=r_skills,
            job_skills=j_skills,
        )
        logger.info(
            f"Match Score: {result.final_score}% (Eligibility: {result.eligibility_pass})"
        )

        # 5. Store Match (Deterministic Only)
        match_record = Match(
            resume_version_id=result.resume_version_id,
            job_id=result.job_id,
            eligibility_pass=result.eligibility_pass,
            required_match_pct=result.required_match_pct,
            optional_match_pct=result.optional_match_pct,
            experience_alignment_pct=result.experience_alignment_pct,
            final_score=result.final_score,
        )
        self.match_repo.create_match(match_record)

        # 6. Apply Semantic Analysis Layer (Additive)
        result = SemanticAnalysisService.analyze_semantics(result, r_skills, j_skills)

        # 7. Strategic Gap Analysis (Level 5/6)
        resume_text = decrypt_text(resume_v.full_text)
        gap_response = StrategicGapService.analyze(r_skills, j_skills, resume_text)
        logger.info(f"Strategic Gaps Identified: {len(gap_response.strategic_gaps)}")

        return result, gap_response

    async def rewrite_bullet(
        self, resume_id: int, version_id: int, bullet: str, missing_skills: list
    ):
        logger.info(
            f"Rewrite requested for Resume {resume_id} Version {version_id} with skills {missing_skills}"
        )

        # 1. Context Awareness: Get Strategic Gaps
        version = self.resume_repo.get_version(resume_id, version_id)
        if not version:
            raise ValueError("Version not found")

        # 2. Risk-Based Prompt Modification & Logging
        refined_skills = []
        for skill in missing_skills:
            # Heuristic check since we are inside a specific bullet context
            if skill.lower() in SKILL_ONTOLOGY:
                # Abstraction Gap logic -> Suggest umbrella term
                logger.info(f"Applying Safe Abstraction Upgrade for skill: {skill}")
                refined_skills.append(f"{skill} (use as umbrella term)")
            else:
                # Log potential risk (True Gap)
                # We do not block here as per schema constraints, but we log the 'High Risk' intent.
                logger.warning(f"Injecting potential True Gap/High Risk skill: {skill}")
                refined_skills.append(skill)

        # 3. Call Rewrite LLM
        new_text = await RewriteService.rewrite_bullet(bullet, refined_skills)

        # 4. Create Draft Version
        draft = self.version_manager.create_draft_version(
            resume_id, version_id, bullet, new_text
        )
        logger.info(f"Draft Version {draft.version_number} created (ID: {draft.id})")

        return draft, new_text

    def get_strategic_gap_analysis(
        self, resume_id: int, job_id: int
    ) -> StrategicGapResponse:
        # 1. Get Approved Resume Version
        resume_v = self.resume_repo.get_approved_version(resume_id)
        if not resume_v:
            # Fallback to latest
            resume_v = self.resume_repo.get_latest_version(resume_id)

        if not resume_v:
            return StrategicGapResponse(strategic_gaps=[])

        # 2. Get Job
        job = self.job_repo.get_job_by_id(job_id)
        if not job:
            return StrategicGapResponse(strategic_gaps=[])

        # 3. Prepare Data
        r_skills = [
            SkillCanonical(**s)
            for s in resume_v.structured_skills_json.get("skills", [])
        ]
        j_skills = [
            SkillCanonical(**s) for s in job.structured_skills_json.get("skills", [])
        ]

        # Use collapsed skills to match the deterministic engine logic
        r_skills = SkillGroupingService.collapse(r_skills)
        j_skills = SkillGroupingService.collapse(j_skills)

        # Decrypt text for analysis
        full_text = decrypt_text(resume_v.full_text)

        # 4. Run Analysis
        return StrategicGapService.analyze(r_skills, j_skills, full_text)

    def simulate_rewrite_impact(
        self,
        resume_id: int,
        job_id: int,
        skills_to_inject: list,
        original_text: str = "",
        rewritten_text: str = "",
    ) -> SimulationResponse:
        """
        Level 6: Optimization Impact Simulation.
        Calculates score delta if specific skills are added.
        Deterministic: Re-uses MatchingService in-memory.
        """
        logger.info(
            f"Simulating impact for Resume {resume_id} Job {job_id} injecting {skills_to_inject}"
        )

        # 1. Get Job
        job = self.job_repo.get_job_by_id(job_id)
        if not job:
            raise ValueError("Job not found")

        # 2. Get Current Resume Skills
        resume_v = self.resume_repo.get_approved_version(resume_id)
        if not resume_v:
            resume_v = self.resume_repo.get_latest_version(resume_id)

        r_skills_raw = [
            SkillCanonical(**s)
            for s in resume_v.structured_skills_json.get("skills", [])
        ]
        j_skills_raw = [
            SkillCanonical(**s) for s in job.structured_skills_json.get("skills", [])
        ]

        r_skills_collapsed = SkillGroupingService.collapse(r_skills_raw)
        j_skills_collapsed = SkillGroupingService.collapse(j_skills_raw)

        # 3. Calculate Original Match (Baseline)
        original_match = MatchingService.calculate_match(
            resume_version_id=resume_v.id,
            job_id=job.id,
            resume_skills=r_skills_collapsed,
            job_skills=j_skills_collapsed,
        )

        # 4. Simulate Injection
        # We optimistically assume the injection adds the skills successfully
        # Create new SkillCanonical objects for the injection list
        simulated_skills = r_skills_collapsed.copy()

        # Check against duplicates
        existing_names = {s.canonical_name for s in simulated_skills}

        for skill_name in skills_to_inject:
            # We must collapse the injected skill too to match engine expectations
            # (e.g. if user injects "nlp", ensure it maps correctly if grouping applies)
            # Create a temporary list to use the collapse service
            temp_skill = [SkillCanonical(canonical_name=skill_name, required=False)]
            collapsed_temp = SkillGroupingService.collapse(temp_skill)

            if collapsed_temp:
                final_name = collapsed_temp[0].canonical_name
                if final_name not in existing_names:
                    simulated_skills.append(collapsed_temp[0])
                    existing_names.add(final_name)

        # 5. Calculate Simulated Match
        simulated_match = MatchingService.calculate_match(
            resume_version_id=resume_v.id,
            job_id=job.id,
            resume_skills=simulated_skills,  # The augmented list
            job_skills=j_skills_collapsed,
        )

        # 6. Semantic Overlap Simulation
        # If texts are provided (during rewrite flow), calculate actual overlap.
        # Otherwise default to 0.0 (pre-computation or theoretical simulation).
        overlap = 0.0
        if original_text and rewritten_text:
            overlap = StrategicActionService.calculate_text_overlap(
                original_text, rewritten_text
            )

        delta = simulated_match.final_score - original_match.final_score
        logger.info(f"Simulation result: Delta {delta} (Overlap: {overlap:.2f})")

        # 7. Compute Deltas
        return SimulationResponse(
            original_score=original_match.final_score,
            simulated_score=simulated_match.final_score,
            score_delta=delta,
            original_req_match=original_match.required_match_pct,
            simulated_req_match=simulated_match.required_match_pct,
            req_match_delta=simulated_match.required_match_pct
            - original_match.required_match_pct,
            semantic_overlap=overlap,
        )
