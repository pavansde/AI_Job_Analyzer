import re
from typing import List, Dict, Optional
from app.schemas.common import SkillRaw, SkillCanonical

class CanonicalizationService:
    """
    Implements Skill Extraction & Canonicalization Rules.
    Enforces strict concrete skill representation and filters abstractions.
    """

    # 1. Abstraction Blacklist (Static)
    # Generic meta-categories that should not be used for scoring
    ABSTRACTION_BLACKLIST = {
        "llm frameworks",
        "llm providers",
        "cloud platform",
        "ai tools",
        "ml systems",
        "llm systems",
        "frameworks",
        "platform",
        "technologies",
        "version control systems",
        "databases",
        "programming languages",
        "libraries",
        "tools",
        "concepts",
        "fundamentals",
        "llm app integration"
    }

    # 2. Concept Mappings (Static)
    # Normalizes synonyms, abbreviations, and variations to a single concrete token
    CONCEPT_MAPPINGS = {
        # Core AI/ML
        "natural language processing": "nlp",
        "natural_language_processing": "nlp",
        "machine learning": "machine learning",
        "ml": "machine learning",
        "artificial intelligence": "artificial intelligence",
        "ai": "artificial intelligence",
        "rag": "retrieval augmented generation",
        "retrieval_augmented_generation": "retrieval augmented generation",
        
        # Languages & Frameworks
        "js": "javascript",
        "ts": "typescript",
        "py": "python",
        "reactjs": "react",
        "node": "node.js",
        "cpp": "c++",
        "dotnet": ".net",
        "postgres": "postgresql",
        
        # Cloud
        "aws": "amazon web services",
        "gcp": "google cloud",
        "azure": "azure"
    }

    @classmethod
    def validate_name(cls, name: str) -> Optional[str]:
        """
        Public validator that applies strict canonicalization rules.
        Used by other services to ensure compliance.
        """
        return cls._canonicalize_name(name)

    @classmethod
    def _canonicalize_name(cls, name: str) -> str | None:
        if not name:
            return None

        # 1. Lowercase and Basic Cleanup
        name = name.lower().strip()
        
        # 2. Strict Format Enforcement
        # Replace underscores with spaces (Handle snake_case inputs)
        name = name.replace("_", " ")
        
        # Collapse multiple spaces
        name = re.sub(r'\s+', ' ', name)
        
        # Remove trailing punctuation
        name = re.sub(r'[.,;:]+$', '', name)
        
        # 3. Apply Concept Mapping (Duplicate Normalization)
        # This resolves "ml" -> "machine learning" before blacklist checks
        name = cls.CONCEPT_MAPPINGS.get(name, name)
        
        # 4. Abstraction Filter Layer
        if name in cls.ABSTRACTION_BLACKLIST:
            return None
            
        # 5. Generic Ending Check (Heuristic for uncaught abstractions)
        # If it ends with a generic word but isn't a known valid skill
        # (Conservative check to prevent over-filtering valid skills like "entity framework")
        # We rely primarily on the explicit blacklist, but this catches obvious "X tools"
        if name.endswith(" tools") or name.endswith(" systems") or name.endswith(" technologies"):
             # Only reject if it looks generic (simple heuristic could be expanded)
             if name not in cls.CONCEPT_MAPPINGS.values():
                 # Log logic would go here
                 return None

        # 6. Character Validation
        # Allowed: alphanumeric, space, +, ., #
        if not re.match(r'^[a-z0-9.#+\s]+$', name):
            return None
            
        # 7. Length Validation
        if len(name) < 2 or len(name) > 64:
            return None
            
        return name

    @classmethod
    def canonicalize_skills(cls, raw_skills: List[SkillRaw], source_type: str) -> List[SkillCanonical]:
        """
        Processes a list of raw skills into a deduplicated, valid list of canonical skills.
        """
        if source_type not in ("job", "resume"):
            raise ValueError("source_type must be 'job' or 'resume'")

        canonical_map: Dict[str, SkillCanonical] = {}
        
        for raw in raw_skills:
            c_name = cls._canonicalize_name(raw.name)
            
            if not c_name:
                continue
            
            # Logic for Required Field
            is_required = False
            
            if source_type == "resume":
                is_required = False
            elif source_type == "job":
                if raw.required is None:
                    is_required = True
                else:
                    is_required = raw.required
            
            years = raw.years

            if c_name in canonical_map:
                existing = canonical_map[c_name]
                
                # Merge Rules
                new_required = existing.required or is_required
                
                existing_years = existing.years
                new_years = years
                
                final_years = None
                if existing_years is not None and new_years is not None:
                    final_years = max(existing_years, new_years)
                elif existing_years is not None:
                    final_years = existing_years
                else:
                    final_years = new_years

                canonical_map[c_name] = SkillCanonical(
                    canonical_name=c_name,
                    years=final_years,
                    required=new_required
                )
            else:
                canonical_map[c_name] = SkillCanonical(
                    canonical_name=c_name,
                    years=years,
                    required=is_required
                )

        result_skills = list(canonical_map.values())

        if source_type == "job" and result_skills:
             if all(not s.required for s in result_skills):
                 # Soft failure fallback: make all required if none are
                 # (To prevent empty requirement sets)
                 for s in result_skills:
                     s.required = True

        return result_skills
