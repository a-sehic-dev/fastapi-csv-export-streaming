"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, get_db
from app.models import Base
from app.routers import export
from app.seed import seed_leads


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create tables and seed data on startup."""
    Base.metadata.create_all(bind=engine)
    seed_leads(50)
    yield
    # Shutdown: nothing to do


app = FastAPI(
    title="Leads CSV Export API",
    description="Stream leads as CSV by date range.",
    lifespan=lifespan,
)

app.include_router(export.router)
