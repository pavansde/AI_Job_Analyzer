from fastapi import FastAPI
import logging
import sys
from app.database.session import engine
from app.database.base import Base
# Import models to register them with metadata
from app.models import domain
from app.api.routes import router as api_router

# Configure Logging to ensure it shows in Uvicorn stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

# Create database tables (Phase 1 initialization)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Resume-Job Alignment Engine")

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
def health_check():
    return {"status": "ok", "phase": 6, "db_status": "configured"}
