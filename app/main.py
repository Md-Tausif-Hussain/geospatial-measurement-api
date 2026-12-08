
from fastapi import FastAPI

from app.routes.files import router as files_router

app = FastAPI(
    title="Geospatial File Measurement API",
    description="Upload and measure geospatial files.",
    version="1.0.0"
)

app.include_router(
    files_router,
    prefix="/api/files",
    tags=["Files"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Geospatial File Measurement API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
