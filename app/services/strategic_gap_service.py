from typing import List, Dict
from app.schemas.common import SkillCanonical, StrategicGap, StrategicGapResponse
from app.services.skill_ontology import SKILL_ONTOLOGY

class StrategicGapService:
    """
    Implements the Strategic Gap Resolution Engine (Level 5).
    Deterministic, rule-driven, read-only analysis.
    """

    @staticmethod
    def analyze(
        resume_skills: List[SkillCanonical],
        job_skills: List[SkillCanonical],
        resume_full_text: str
    ) -> StrategicGapResponse:
        
        if not resume_full_text:
            return StrategicGapResponse(strategic_gaps=[])

        # 1. Deterministically Recompute Missing Required Skills
        # (This ensures the engine is self-contained and consistent with matching logic)
        r_skills_set = {s.canonical_name.lower() for s in resume_skills}
        j_req_skills = {s.canonical_name.lower() for s in job_skills if s.required}
        
        missing_skills = j_req_skills - r_skills_set
        
        if not missing_skills:
            return StrategicGapResponse(strategic_gaps=[])

        # 2. Build Ontology Maps
        # Key -> Children
        ontology = SKILL_ONTOLOGY
        
        # Child -> Key
        child_to_parent: Dict[str, str] = {}
        for parent, children in ontology.items():
            for child in children:
                child_to_parent[child] = parent

        # 3. Analyze Each Gap
        gaps: List[StrategicGap] = []
        normalized_text = resume_full_text.lower()

        for skill in missing_skills:
            # Default to True Gap
            gap_type = "true_gap"
            confidence = "high"
            recommended_action = "Do not insert unless genuinely experienced"
            suggested_section = "none"
            risk_level = "high"

            # --- Rule A: Abstraction Gap (Parent Missing, Child Present) ---
            # If missing skill is a Parent Category (e.g., "Machine Learning")
            # And resume contains one of its Children (e.g., "RAG")
            if skill in ontology:
                children = ontology[skill]
                # Check if any child is in resume skills
                if any(child in r_skills_set for child in children):
                    gap_type = "abstraction_gap"
                    confidence = "high"
                    recommended_action = "Add umbrella term referencing existing work"
                    suggested_section = "summary"
                    risk_level = "low"

            # --- Rule B: Framework Gap (Sibling Missing, Sibling Present) ---
            # If missing skill is a specific tool (e.g., "LangChain")
            # And resume contains a Sibling (e.g., "LlamaIndex")
            elif skill in child_to_parent:
                parent = child_to_parent[skill]
                siblings = ontology.get(parent, [])
                # Check if any sibling (excluding self) is in resume skills
                if any(sib in r_skills_set for sib in siblings if sib != skill):
                    gap_type = "framework_gap"
                    confidence = "medium"
                    recommended_action = "Explicitly mention framework only if actually used"
                    suggested_section = "project"
                    risk_level = "medium"
            
            # --- Rule C: Terminology Gap (Keyword Overlap) ---
            # If the missing skill string is found inside the text (but not exact match caught by canonicalization)
            # Or if it matches a known loose mapping (simplified logic here uses substring)
            if gap_type == "true_gap": # Only check if not already classified
                if skill in normalized_text:
                    # It's in the text but not in structured skills? 
                    # This implies extraction missed it, or it's part of a sentence.
                    gap_type = "terminology_gap"
                    confidence = "high"
                    recommended_action = "Rephrase existing content to highlight this keyword"
                    suggested_section = "experience"
                    risk_level = "low"
            
            # Create Result Object
            gaps.append(StrategicGap(
                skill=skill,
                gap_type=gap_type,
                confidence=confidence,
                recommended_action=recommended_action,
                suggested_section=suggested_section,
                risk_level=risk_level
            ))

        return StrategicGapResponse(strategic_gaps=gaps)
