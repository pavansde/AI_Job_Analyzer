from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict, Set
from app.schemas.common import SkillCanonical, MatchResult

class MatchingService:
    """
    Implements Deterministic Matching Engine (Section 5).
    No embeddings. No fuzzy matching. Pure deterministic logic.
    """

    @staticmethod
    def calculate_match(
        resume_version_id: int,
        job_id: int,
        resume_skills: List[SkillCanonical],
        job_skills: List[SkillCanonical]
    ) -> MatchResult:
        
        # Helper for deterministic rounding to 2 decimals
        def to_dec(val: float) -> Decimal:
            return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # 1. Organize Data
        # Maps for O(1) attribute lookup
        resume_map: Dict[str, SkillCanonical] = {s.canonical_name: s for s in resume_skills}
        
        # Split Job skills into Required and Optional sets
        job_req_map: Dict[str, SkillCanonical] = {s.canonical_name: s for s in job_skills if s.required}
        job_opt_map: Dict[str, SkillCanonical] = {s.canonical_name: s for s in job_skills if not s.required}

        # Sets of names for set operations
        R: Set[str] = set(resume_map.keys())
        J_required: Set[str] = set(job_req_map.keys())
        J_optional: Set[str] = set(job_opt_map.keys())

        # Cardinalities
        len_R = len(R)
        len_J_req = len(J_required)
        len_J_opt = len(J_optional)

        # Intersections
        intersection_req = R.intersection(J_required)
        intersection_opt = R.intersection(J_optional)
        
        len_intersection_req = len(intersection_req)
        len_intersection_opt = len(intersection_opt)

        # 2. Eligibility Gate (Section 5.2)
        # Failure Behavior (Section 8): Resume empty -> eligibility false
        eligibility_pass = False
        
        if len_R == 0:
            eligibility_pass = False
        elif len_J_req == 0:
            # If |J_required| = 0 -> Eligibility automatically true
            eligibility_pass = True
        else:
            # If |J_required| > 0
            req_ratio = len_intersection_req / len_J_req
            if req_ratio >= 0.60:
                eligibility_pass = True

        # 3. Required Match % (Section 5.3)
        required_match_pct = 0.0
        if len_J_req == 0:
            required_match_pct = 100.0
        else:
            required_match_pct = (len_intersection_req / len_J_req) * 100.0

        # 4. Optional Match % (Section 5.4)
        optional_match_pct = 0.0
        if len_J_opt > 0:
            optional_match_pct = (len_intersection_opt / len_J_opt) * 100.0
        else:
            optional_match_pct = 0.0

        # 5. Experience Alignment % (Section 5.5)
        experience_alignment_pct = 0.0
        
        # Only calculate if there are matched required skills
        if len_intersection_req > 0:
            sum_alignment = 0.0
            for name in intersection_req:
                r_skill = resume_map[name]
                j_skill = job_req_map[name]
                
                r_years = r_skill.years
                j_years = j_skill.years
                
                alignment_i = 1.0
                
                # If both years_resume AND years_required not null
                if r_years is not None and j_years is not None:
                    # Avoid division by zero if j_years is 0 (unlikely but safe)
                    if j_years > 0:
                        ratio = r_years / j_years
                        alignment_i = min(ratio, 1.0)
                    else:
                        alignment_i = 1.0
                else:
                    alignment_i = 1.0
                
                sum_alignment += alignment_i
            
            experience_alignment_pct = (sum_alignment / len_intersection_req) * 100.0
        else:
            experience_alignment_pct = 0.0

        # 6. Final Score (Section 5.6)
        final_score = 0.0
        
        if not eligibility_pass:
            final_score = required_match_pct
        else:
            final_score = (
                (0.5 * required_match_pct) +
                (0.3 * experience_alignment_pct) +
                (0.2 * optional_match_pct)
            )

        return MatchResult(
            resume_version_id=resume_version_id,
            job_id=job_id,
            eligibility_pass=eligibility_pass,
            required_match_pct=to_dec(required_match_pct),
            optional_match_pct=to_dec(optional_match_pct),
            experience_alignment_pct=to_dec(experience_alignment_pct),
            final_score=to_dec(final_score)
        )
