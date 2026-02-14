from sqlalchemy.orm import Session
from app.models.domain import Match

class MatchRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_match(self, match: Match) -> Match:
        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match

    def get_match(self, resume_version_id: int, job_id: int) -> Match | None:
        return self.db.query(Match).filter(
            Match.resume_version_id == resume_version_id,
            Match.job_id == job_id
        ).first()
