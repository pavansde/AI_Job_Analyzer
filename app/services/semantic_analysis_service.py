from decimal import Decimal, ROUND_HALF_UP
from typing import List, Dict
from app.schemas.common import MatchResult, SkillCanonical, GapBreakdown
from app.services.skill_ontology import SKILL_ONTOLOGY

class SemanticAnalysisService:
    """
    Implements Semantic Skill Analysis Layer (Additive).
    Does NOT modify deterministic scoring.
    """

    @staticmethod
    def analyze_semantics(
        match_result: MatchResult,
        resume_skills: List[SkillCanonical],
        job_skills: List[SkillCanonical]
    ) -> MatchResult:
        """
        Enhances a deterministic MatchResult with semantic insights.
        Calculates semantic alignment and classifies gaps.
        """
        
        # 1. Identify Missing Required Skills (Deterministic Base)
        resume_names = {s.canonical_name for s in resume_skills}
        job_req_names = {s.canonical_name for s in job_skills if s.required}
        
        # Determine strict matches
        strict_matches = job_req_names.intersection(resume_names)
        missing_required = job_req_names - resume_names
        
        if not missing_required:
            # Perfect match, no semantics needed
            match_result.semantic_alignment_pct = Decimal("100.00")
            match_result.gap_breakdown = GapBreakdown()
            return match_result

        # 2. Build Inverse Ontology Map for O(1) lookup
        # Map: Skill -> List of Clusters it belongs to
        skill_to_clusters: Dict[str, List[str]] = {}
        for cluster, members in SKILL_ONTOLOGY.items():
            # Add cluster key itself
            if cluster not in skill_to_clusters:
                skill_to_clusters[cluster] = []
            # Add members
            for member in members:
                if member not in skill_to_clusters:
                    skill_to_clusters[member] = []
                skill_to_clusters[member].append(cluster)

        # 3. Classify Gaps
        true_gaps = []
        terminology_gaps = []
        framework_gaps = []
        
        # Counter for semantic "wins" (Strict + Terminology + Framework)
        semantic_match_count = len(strict_matches)

        for missing in missing_required:
            classification = "True Gap"
            
            # Check Terminology Gap (Parent-Child Relationship)
            # Rule: If Missing is a Cluster Key, and Resume has a Member
            if missing in SKILL_ONTOLOGY:
                children = SKILL_ONTOLOGY[missing]
                # Intersection of children and resume skills
                if set(children).intersection(resume_names):
                    classification = "Terminology Gap"

            # Rule: If Missing is a Member, and Resume has the Cluster Key (Parent)
            # (Less common, usually implies generic resume vs specific job, but valid semantic link)
            if classification == "True Gap" and missing in skill_to_clusters:
                clusters = skill_to_clusters[missing]
                if set(clusters).intersection(resume_names):
                    classification = "Terminology Gap"

            # Check Framework Gap (Sibling Relationship)
            if classification == "True Gap" and missing in skill_to_clusters:
                clusters = skill_to_clusters[missing]
                for cluster in clusters:
                    siblings = SKILL_ONTOLOGY.get(cluster, [])
                    # If resume has any sibling
                    if set(siblings).intersection(resume_names):
                        classification = "Framework Gap"
                        break
            
            # Assign
            if classification == "Terminology Gap":
                terminology_gaps.append(missing)
                semantic_match_count += 1
            elif classification == "Framework Gap":
                framework_gaps.append(missing)
                semantic_match_count += 1
            else:
                true_gaps.append(missing)

        # 4. Calculate Semantic Alignment Score
        total_required = len(job_req_names)
        semantic_score = Decimal("0.00")
        
        if total_required > 0:
            raw_score = (semantic_match_count / total_required) * 100
            semantic_score = Decimal(str(raw_score)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # 5. Populate Result
        match_result.semantic_alignment_pct = semantic_score
        match_result.gap_breakdown = GapBreakdown(
            true_gaps=true_gaps,
            terminology_gaps=terminology_gaps,
            framework_gaps=framework_gaps
        )
        
        return match_result
