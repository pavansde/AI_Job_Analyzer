from sqlalchemy.orm import Session
from sqlalchemy import select, update, func
from app.models.domain import Resume, ResumeVersion, VersionStatus

class ResumeRepository:
    def __init__(self, db: Session):
        self.db = db

    # --- Resume Entity Methods ---
    def get_resume_by_hash(self, r_hash: str) -> Resume | None:
        return self.db.query(Resume).filter(Resume.resume_hash == r_hash).first()

    def get_resume_by_id(self, resume_id: int) -> Resume | None:
        return self.db.query(Resume).filter(Resume.id == resume_id).first()

    def create_resume(self, resume: Resume) -> Resume:
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    # --- Resume Version Methods ---
    def get_version(self, resume_id: int, version_id: int) -> ResumeVersion | None:
        return self.db.query(ResumeVersion).filter(
            ResumeVersion.resume_id == resume_id, 
            ResumeVersion.id == version_id
        ).first()

    def get_latest_version(self, resume_id: int) -> ResumeVersion | None:
        return self.db.query(ResumeVersion)\
            .filter(ResumeVersion.resume_id == resume_id)\
            .order_by(ResumeVersion.version_number.desc())\
            .first()

    def get_approved_version(self, resume_id: int) -> ResumeVersion | None:
        return self.db.query(ResumeVersion)\
            .filter(ResumeVersion.resume_id == resume_id, ResumeVersion.status == VersionStatus.APPROVED)\
            .first()

    def get_next_version_number(self, resume_id: int) -> int:
        stmt = select(func.max(ResumeVersion.version_number)).where(ResumeVersion.resume_id == resume_id)
        result = self.db.execute(stmt).scalar()
        return (result or 0) + 1

    def create_version(self, version: ResumeVersion) -> ResumeVersion:
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version

    def activate_version(self, resume_id: int, version_id: int):
        """
        Atomically activates a specific version and sets all others to DRAFT.
        """
        with self.db.begin_nested():
            self.db.execute(
                update(ResumeVersion)
                .where(ResumeVersion.resume_id == resume_id)
                .values(status=VersionStatus.DRAFT)
            )
            result = self.db.execute(
                update(ResumeVersion)
                .where(ResumeVersion.id == version_id)
                .where(ResumeVersion.resume_id == resume_id)
                .values(status=VersionStatus.APPROVED)
            )
            if result.rowcount == 0:
                raise ValueError(f"Version {version_id} not found for resume {resume_id}")
        self.db.commit()

    def approve_version_with_skills(self, resume_id: int, version_id: int, structured_skills: dict):
        """
        Approves a version and updates its skills in a single transaction.
        Enforces: Only one approved version.
        """
        with self.db.begin_nested():
            # 1. Set ALL to DRAFT
            self.db.execute(
                update(ResumeVersion)
                .where(ResumeVersion.resume_id == resume_id)
                .values(status=VersionStatus.DRAFT)
            )
            
            # 2. Set TARGET to APPROVED with new skills
            result = self.db.execute(
                update(ResumeVersion)
                .where(ResumeVersion.id == version_id)
                .where(ResumeVersion.resume_id == resume_id)
                .values(
                    status=VersionStatus.APPROVED,
                    structured_skills_json=structured_skills
                )
            )
            
            if result.rowcount == 0:
                raise ValueError(f"Version {version_id} not found for resume {resume_id}")
                
        self.db.commit()
        
    def get_history(self, resume_id: int):
        return self.db.query(ResumeVersion)\
            .filter(ResumeVersion.resume_id == resume_id)\
            .order_by(ResumeVersion.version_number.desc())\
            .all()
