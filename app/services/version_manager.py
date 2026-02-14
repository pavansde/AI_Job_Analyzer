from sqlalchemy.orm import Session
from app.models.domain import ResumeVersion, VersionStatus
from app.repositories.resume_repo import ResumeRepository
from app.services.normalization_service import NormalizationService
from app.services.llm_service import LLMService
from app.core.security import compute_hash, encrypt_text, decrypt_text
from app.schemas.common import ResumeVersionCreate

class VersionManager:
    """
    Manages the lifecycle of resume versions: Creation, Drafts, Approval.
    Implements Section 6 (Version Management) and Section 7.3 (Approval Flow).
    """

    def __init__(self, db: Session):
        self.db = db
        self.repo = ResumeRepository(db)

    def create_draft_version(self, resume_id: int, base_version_id: int, old_bullet: str, new_bullet: str) -> ResumeVersion:
        """
        Creates a new draft version by replacing a bullet point in the base version.
        """
        base_version = self.repo.get_version(resume_id, base_version_id)
        if not base_version:
            raise ValueError("Base version not found")

        # Decrypt text for manipulation
        decrypted_text = decrypt_text(base_version.full_text)

        # 1. Construct new full text
        # Replace first occurrence
        new_full_text = decrypted_text.replace(old_bullet, new_bullet, 1)

        # 2. Normalize and Hash
        normalized = NormalizationService.normalize(new_full_text)
        v_hash = compute_hash(normalized)

        # 3. Create Draft
        next_version = self.repo.get_next_version_number(resume_id)
        
        # Encrypt before storage
        encrypted_new_text = encrypt_text(new_full_text)
        
        draft = ResumeVersion(
            resume_id=resume_id,
            version_number=next_version,
            version_hash=v_hash,
            full_text=encrypted_new_text,
            structured_skills_json={"skills": []}, # Empty for draft
            status=VersionStatus.DRAFT
        )
        
        return self.repo.create_version(draft)

    async def approve_version(self, resume_id: int, version_id: int) -> ResumeVersion:
        """
        Approves a draft version.
        Triggers: Re-extraction -> Canonicalization -> Atomic Activation.
        """
        target_version = self.repo.get_version(resume_id, version_id)
        if not target_version:
            raise ValueError("Version not found")
        
        if target_version.status == VersionStatus.APPROVED:
            return target_version

        # 1. Re-run Extraction on full text (Section 7.3)
        # Decrypt for extraction
        text_to_extract = decrypt_text(target_version.full_text)
        
        try:
            # Source Type is RESUME because we are extracting from a resume text
            canonical_skills = await LLMService.extract_and_canonicalize(text_to_extract, source_type="resume")
        except Exception as e:
            # Rollback logic (Action fails, DB remains unchanged)
            raise RuntimeError(f"Approval failed during extraction: {str(e)}")

        if not canonical_skills:
             raise RuntimeError("Approval failed: Extracted skills empty.")

        # 2. Prepare JSON structure
        structured_skills = {"skills": [s.model_dump() for s in canonical_skills]}

        # 3. Atomic Activation (DB Transaction)
        self.repo.approve_version_with_skills(resume_id, version_id, structured_skills)

        # Refresh to get updated state
        self.db.refresh(target_version)
        return target_version