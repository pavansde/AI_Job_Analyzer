import os
from typing import List
from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

class RewriteService:
    """
    Implements Rewrite LLM Logic (Section 7.2).
    """
    @staticmethod
    def _load_prompt() -> str:
        prompt_path = os.path.join(os.path.dirname(__file__), "../prompts/rewrite.txt")
        try:
            with open(prompt_path, "r") as f:
                return f.read()
        except FileNotFoundError:
            raise RuntimeError("Rewrite prompt template not found.")

    @staticmethod
    async def rewrite_bullet(original_bullet: str, missing_skills: List[str]) -> str:
        """
        Calls LLM to rewrite a specific bullet point.
        """
        if not original_bullet or not missing_skills:
            return original_bullet
            
        template = RewriteService._load_prompt()
        formatted_prompt = template.format(
            original_bullet=original_bullet,
            missing_skills=", ".join(missing_skills)
        )
        
        try:
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a precise resume editor."},
                    {"role": "user", "content": formatted_prompt}
                ],
                temperature=0.2, # Low temperature for deterministic behavior
                max_tokens=200
            )
            content = response.choices[0].message.content.strip()
            return content
        except Exception as e:
            # Failure behavior: Reject rewrite
            raise RuntimeError(f"Rewrite LLM call failed: {str(e)}")
