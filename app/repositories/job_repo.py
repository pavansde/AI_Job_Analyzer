from sqlalchemy.orm import Session
from app.models.domain import Job

class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_job_by_hash(self, j_hash: str) -> Job | None:
        return self.db.query(Job).filter(Job.job_hash == j_hash).first()

    def get_job_by_id(self, job_id: int) -> Job | None:
        return self.db.query(Job).filter(Job.id == job_id).first()

    def create_job(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job
