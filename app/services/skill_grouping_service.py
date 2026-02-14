from typing import List, Dict, Optional
from app.schemas.common import SkillCanonical
from app.core.skill_groups import SKILL_GROUPS
from app.services.canonicalization_service import CanonicalizationService

class SkillGroupingService:
    """
    Implements deterministic hierarchical skill grouping.
    Enforces CanonicalizationService rules on output to prevent abstraction leakage.
    """

    @staticmethod
    def collapse(skills: List[SkillCanonical]) -> List[SkillCanonical]:
        """
        Deterministically collapse skills into grouped canonical names.
        
        Validation:
        - Resulting target_name must pass CanonicalizationService.validate_name.
        - If target_name is blacklisted (e.g. abstraction), the skill is discarded.
        """
        if not skills:
            return []

        grouped_map: Dict[str, SkillCanonical] = {}

        for skill in skills:
            # 1. Determine Target Name
            # Default to current name if not in groups
            raw_target = SKILL_GROUPS.get(skill.canonical_name, skill.canonical_name)

            # 2. Strict Validation Check
            # Ensure the target name is a valid concrete skill and not an abstraction
            valid_target = CanonicalizationService.validate_name(raw_target)
            
            if not valid_target:
                # Skill collapsed into an invalid/blacklisted term -> Discard
                continue

            # 3. Merge or Add
            if valid_target in grouped_map:
                existing = grouped_map[valid_target]
                
                # Merge Required: OR logic
                new_required = existing.required or skill.required
                
                # Merge Years: Max logic
                final_years: Optional[float] = None
                if existing.years is not None and skill.years is not None:
                    final_years = max(existing.years, skill.years)
                elif existing.years is not None:
                    final_years = existing.years
                else:
                    final_years = skill.years
                
                grouped_map[valid_target] = SkillCanonical(
                    canonical_name=valid_target,
                    years=final_years,
                    required=new_required
                )
            else:
                # Create new entry with validated target name
                grouped_map[valid_target] = SkillCanonical(
                    canonical_name=valid_target,
                    years=skill.years,
                    required=skill.required
                )
        
        return list(grouped_map.values())
