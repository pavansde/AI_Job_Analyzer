import json
import os
from typing import List
from openai import AsyncOpenAI
from app.core.config import settings
from app.schemas.common import SkillExtractionResponse, SkillCanonical
from app.services.canonicalization_service import CanonicalizationService

# Initialize Async client
client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

class LLMService:
    @staticmethod
    async def extract_and_canonicalize(text: str, source_type: str) -> List[SkillCanonical]:
        """
        Orchestrates extraction, validation, and canonicalization.
        Enforces failure rules.
        
        Args:
            text: Normalized text to process.
            source_type: "job" or "resume".
        """
        if not text:
            return []

        # 1. Load Prompt
        prompt_path = os.path.join(os.path.dirname(__file__), "../prompts/extraction.txt")
        try:
            with open(prompt_path, "r") as f:
                template = f.read()
        except FileNotFoundError:
            raise RuntimeError("Prompt template not found.")

        # Truncate text to prevent context overflow (approx safety buffer)
        # Using a conservative character limit as a proxy for tokens
        input_text = text[:12000]
        full_prompt = f"{template}\n{input_text}"

        # 2. Call LLM with Retry Logic (Max 1 retry)
        retries = 1
        raw_response = None
        
        for attempt in range(retries + 1):
            try:
                response = await client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a precise data extractor."},
                        {"role": "user", "content": full_prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0
                )
                content = response.choices[0].message.content
                
                # Validate JSON structure via Pydantic
                data = json.loads(content)
                parsed = SkillExtractionResponse(**data)
                raw_response = parsed
                break # Success
            except (json.JSONDecodeError, ValueError, Exception) as e:
                if attempt == retries:
                    # Hard fail on second failure
                    raise RuntimeError(f"Extraction failed after retry: {str(e)}")
                continue

        if not raw_response or not raw_response.skills:
            return []

        # --- DEBUG LOGGING START ---
        print(f"\n[DEBUG] Extraction Source Type: {source_type}", flush=True)
        print("[DEBUG] Raw LLM Response Skills:", flush=True)
        for s in raw_response.skills:
            print(f"  - Name: '{s.name}' | Years: {s.years} | Required: {s.required} (Type: {type(s.required)})", flush=True)
        # --- DEBUG LOGGING END ---

        # 3. Validation Rule: > 50% invalid skills -> hard fail
        # We must check validity BEFORE deduplication to calculate the ratio correctly.
        total_raw = len(raw_response.skills)
        invalid_count = 0
        
        if total_raw > 0:
            for skill in raw_response.skills:
                # We access the internal validation logic of CanonicalizationService
                # to determine if the raw skill string is 'valid'
                valid_name = CanonicalizationService._canonicalize_name(skill.name)
                if not valid_name:
                    invalid_count += 1
            
            invalid_ratio = invalid_count / total_raw
            if invalid_ratio > 0.5:
                raise ValueError(
                    f"Extraction rejected: Too many invalid skills ({invalid_count}/{total_raw}). "
                    "Input text may be low quality or obfuscated."
                )

        # 4. Canonicalize (Logic handled in Phase 2 Service)
        # This handles mapping, formatting, and deduplication
        # Pass source_type to ensure correct default logic for 'required' field
        canonical_skills = CanonicalizationService.canonicalize_skills(raw_response.skills, source_type)
        
        return canonical_skills