from typing import Dict, Set, Tuple
import re

class StrategicActionService:
    """
    Level 6: Strategic Action Orchestration Layer.
    Implements Risk-Based Routing, Safe Rewrite Checks, and Impact Simulation logic.
    Deterministic and Governance-focused.
    """

    # Governance Policy Definition
    GOVERNANCE_POLICY = {
        "true_gap": {
            "risk": "HIGH",
            "status": "BLOCKED",
            "requires_confirmation": True,
            "target_section": "locked",
            "action_message": "True Gap: Explicit confirmation required."
        },
        "framework_gap": {
            "risk": "MEDIUM",
            "status": "CONDITIONAL",
            "requires_confirmation": True,
            "target_section": "project",
            "action_message": "Framework Gap: Verify experience before injecting."
        },
        "terminology_gap": {
            "risk": "LOW",
            "status": "SAFE",
            "requires_confirmation": False,
            "target_section": "experience",
            "action_message": "Terminology Gap: Safe to optimize."
        },
        "abstraction_gap": {
            "risk": "LOW",
            "status": "SAFE",
            "requires_confirmation": False,
            "target_section": "summary",
            "action_message": "Abstraction Gap: Umbrella term upgrade suggested."
        }
    }

    @classmethod
    def get_policy(cls, gap_type: str) -> Dict:
        """
        Retrieves the governance policy for a specific gap type.
        """
        return cls.GOVERNANCE_POLICY.get(gap_type, {
            "risk": "HIGH",
            "status": "BLOCKED",
            "requires_confirmation": True,
            "target_section": "locked",
            "action_message": "Unknown Gap Type: Treat as High Risk."
        })

    @staticmethod
    def calculate_text_overlap(original: str, draft: str) -> float:
        """
        Calculates deterministic semantic overlap (Jaccard Index) of tokens.
        Used to ensure rewrite preserves core meaning (Safe Rewrite Engine).
        Constraint: >= 0.8 usually implies heavy reuse, but for rewrites we expect changes.
        This metric is provided for the UI to display 'preservation score'.
        """
        def tokenize(text: str) -> Set[str]:
            # Simple lowercase alphanumeric tokenization
            return set(re.findall(r'\w+', text.lower()))

        tokens_orig = tokenize(original)
        tokens_draft = tokenize(draft)

        if not tokens_orig:
            return 0.0

        intersection = tokens_orig.intersection(tokens_draft)
        union = tokens_orig.union(tokens_draft)
        
        if not union:
            return 0.0
            
        return len(intersection) / len(union)

    @staticmethod
    def validate_injection(gap_type: str, user_confirmed: bool) -> Tuple[bool, str]:
        """
        Gatekeeper for Rewrite Logic.
        """
        policy = StrategicActionService.get_policy(gap_type)
        
        if policy["status"] == "BLOCKED" and not user_confirmed:
            return False, f"Action Blocked: {policy['action_message']}"
        
        if policy["status"] == "CONDITIONAL" and not user_confirmed:
            return False, f"Action Paused: {policy['action_message']}"
            
        return True, "Authorized"
