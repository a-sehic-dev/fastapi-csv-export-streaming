"""CSV export endpoints with streaming."""
import csv
import io
from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Lead

router = APIRouter(tags=["export"])


def _parse_date(value: str) -> date:
    """Parse YYYY-MM-DD string to date. Raises ValueError if invalid."""
    return datetime.strptime(value, "%Y-%m-%d").date()


def _stream_leads_csv(
    db: Session,
    start_dt: datetime,
    end_dt_exclusive: datetime,
    status: str | None,
):
    """
    Generator that yields CSV rows one at a time.
    Uses server-side cursor iteration (yield_per) to avoid loading all rows into memory.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")

    # Header
    writer.writerow(["id", "email", "status", "created_at"])
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    stmt = (
        select(Lead)
        .where(
            Lead.created_at >= start_dt,
            Lead.created_at < end_dt_exclusive,
        )
        .order_by(Lead.id)
        .execution_options(yield_per=100)
    )
    if status is not None:
        stmt = stmt.where(Lead.status == status)

    for row in db.execute(stmt):
        lead = row[0]
        writer.writerow([
            lead.id,
            lead.email,
            lead.status,
            lead.created_at.isoformat(),
        ])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)


@router.get("/export/leads.csv")
def export_leads_csv(
    start_date: Annotated[str, Query(description="Start date (YYYY-MM-DD)")],
    end_date: Annotated[str, Query(description="End date (YYYY-MM-DD)")],
    status: Annotated[str | None, Query(description="Filter by status")] = None,
    db: Session = Depends(get_db),
):
    """
    Stream leads as CSV for the given date range.
    - start_date is inclusive (00:00:00).
    - end_date is exclusive (range ends at next day 00:00:00).
    """
    try:
        start = _parse_date(start_date)
        end = _parse_date(end_date)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Invalid date format. Use YYYY-MM-DD.",
        )

    if end < start:
        raise HTTPException(
            status_code=422,
            detail="end_date must be >= start_date.",
        )

    start_dt = datetime.combine(start, datetime.min.time())
    end_dt_exclusive = datetime.combine(end, datetime.min.time()) + timedelta(days=1)

    filename_date = datetime.now().strftime("%Y%m%d")
    filename = f"leads_export_{filename_date}.csv"

    return StreamingResponse(
        _stream_leads_csv(db, start_dt, end_dt_exclusive, status),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
