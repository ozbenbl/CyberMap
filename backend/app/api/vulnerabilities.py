from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.core.db import get_session
from app.models.vulnerability import Vulnerability

router = APIRouter(prefix="/api/vulnerabilities", tags=["vulnerabilities"])

@router.get("")
def list_vulnerabilities(
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
):
    stmt = select(Vulnerability).where(Vulnerability.removed_at.is_(None))
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Vulnerability.cve_id.ilike(term), Vulnerability.vendor_project.ilike(term), Vulnerability.product.ilike(term), Vulnerability.vulnerability_name.ilike(term), Vulnerability.short_description.ilike(term)))
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(stmt.order_by(Vulnerability.date_added.desc(), Vulnerability.cve_id.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "items": [{
        "cve_id": r.cve_id, "vendor_project": r.vendor_project, "product": r.product,
        "vulnerability_name": r.vulnerability_name, "short_description": r.short_description,
        "required_action": r.required_action, "date_added": r.date_added.isoformat(),
        "due_date": r.due_date.isoformat(), "ransomware_campaign_use": r.ransomware_campaign_use,
        "cwes": r.cwes or [], "source": r.source,
    } for r in rows]}

@router.get("/stats")
def vulnerability_stats(session: Session = Depends(get_session)):
    base = Vulnerability.removed_at.is_(None)
    total = session.scalar(select(func.count()).where(base)) or 0
    recent = session.scalar(select(func.count()).where(base, Vulnerability.date_added >= func.current_date() - 30)) or 0
    ransomware = session.scalar(select(func.count()).where(base, Vulnerability.ransomware_campaign_use == "Known")) or 0
    return {"total": total, "added_last_30_days": recent, "known_ransomware": ransomware}


@router.get("/analysis")
def vulnerability_analysis(session: Session = Depends(get_session)):
    base = Vulnerability.removed_at.is_(None)

    severity_rows = session.execute(
        select(
            Vulnerability.cvss_severity,
            func.count(Vulnerability.id)
        )
        .where(base)
        .group_by(Vulnerability.cvss_severity)
    ).all()

    severity = {
        str(level or "Bilinmiyor"): count
        for level, count in severity_rows
    }

    ransomware = session.scalar(
        select(func.count())
        .where(base, Vulnerability.ransomware_campaign_use == "Known")
    ) or 0

    total = session.scalar(
        select(func.count()).where(base)
    ) or 0

    return {
        "total": total,
        "ransomware": ransomware,
        "severity": severity,
        "severity_data_available": sum(
            count for level, count in severity.items()
            if level != "Bilinmiyor"
        ) > 0
    }


from datetime import date, timedelta

@router.get("/trends")
def vulnerability_trends(session: Session = Depends(get_session)):
    start = date.today() - timedelta(days=89)

    rows = session.scalars(
        select(Vulnerability)
        .where(
            Vulnerability.removed_at.is_(None),
            Vulnerability.date_added >= start
        )
        .order_by(Vulnerability.date_added)
    ).all()

    daily = {}

    for r in rows:
        day = r.date_added.isoformat()
        if day not in daily:
            daily[day] = {"date": day, "kev": 0, "ransomware": 0}

        daily[day]["kev"] += 1

        if r.ransomware_campaign_use == "Known":
            daily[day]["ransomware"] += 1

    today = date.today()

    def count_days(days):
        since = today - timedelta(days=days - 1)
        selected = [r for r in rows if r.date_added >= since]
        return {
            "total": len(selected),
            "ransomware": sum(
                1 for r in selected
                if r.ransomware_campaign_use == "Known"
            )
        }

    return {
        "daily": list(daily.values()),
        "last_7": count_days(7),
        "last_30": count_days(30),
        "last_90": count_days(90)
    }
