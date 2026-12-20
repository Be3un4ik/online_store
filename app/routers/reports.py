
import json
from datetime import datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth.permissions import require_roles
from app.db.session import get_db
from app.models.user import UserAccount
from app.reports.report_service import ReportService
from app.reports.report_export import export_to_csv, export_to_json


router = APIRouter(prefix="/reports", tags=["Reports"])


def build_report_response(
    data: list[dict],
    report_title: str,
    current_user: UserAccount,
    date_from: datetime | None,
    date_to: datetime | None,
    export_format: str
) -> Response:
    generated_at = datetime.now(timezone.utc)

    metadata = {
        "report_title": report_title,
        "parameters": {
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None
        },
        "generated_at": generated_at.isoformat(),
        "generated_by": current_user.login
    }

    if export_format == "json":
        content = export_to_json({
            "metadata": metadata,
            "data": data
        })

        return Response(
            content=content,
            media_type="application/json",
            headers={
                "Content-Disposition": 'attachment; filename="report.json"'
            }
        )

    if export_format == "csv":
        csv_content = export_to_csv(data)

        metadata_lines = [
            f"# Отчёт: {report_title}",
            f"# Параметры: {json.dumps(metadata['parameters'], ensure_ascii=False)}",
            f"# Дата формирования: {metadata['generated_at']}",
            f"# Сформировал: {metadata['generated_by']}"
        ]

        content = (
                "\ufeff"
                + "\n".join(metadata_lines)
                + "\n"
                + csv_content.lstrip("\ufeff")
        )

        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="report.csv"'
            }
        )

    raise HTTPException(
        status_code=400,
        detail="Формат должен быть csv или json"
    )


def validate_period(
    date_from: datetime | None,
    date_to: datetime | None
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=400,
            detail="Начальная дата не может быть позже конечной"
        )


def generate_report(
    report_method: Callable,
    report_title: str,
    db: Session,
    current_user: UserAccount,
    date_from: datetime | None,
    date_to: datetime | None,
    export_format: str
) -> Response:
    validate_period(date_from, date_to)

    service = ReportService(db)

    data = report_method(
        date_from=date_from,
        date_to=date_to
    )

    return build_report_response(
        data=data,
        report_title=report_title,
        current_user=current_user,
        date_from=date_from,
        date_to=date_to,
        export_format=export_format
    )


@router.get("/sales/products")
def sales_by_products(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    export_format: str = Query(default="json", alias="format"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("manager", "admin")
    )
):
    service = ReportService(db)

    return generate_report(
        service.sales_by_products,
        "Продажи по товарам",
        db,
        current_user,
        date_from,
        date_to,
        export_format
    )


@router.get("/sales/customers")
def sales_by_customers(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    export_format: str = Query(default="json", alias="format"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("manager", "admin")
    )
):
    service = ReportService(db)

    return generate_report(
        service.sales_by_customers,
        "Продажи по покупателям",
        db,
        current_user,
        date_from,
        date_to,
        export_format
    )


@router.get("/employees")
def employee_performance(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    export_format: str = Query(default="json", alias="format"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("manager", "admin")
    )
):
    service = ReportService(db)

    return generate_report(
        service.employee_performance,
        "Эффективность сотрудников",
        db,
        current_user,
        date_from,
        date_to,
        export_format
    )


@router.get("/suppliers")
def supplier_purchases(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    export_format: str = Query(default="json", alias="format"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("manager", "admin")
    )
):
    service = ReportService(db)

    return generate_report(
        service.supplier_purchases,
        "Закупки у поставщиков",
        db,
        current_user,
        date_from,
        date_to,
        export_format
    )


@router.get("/inventory")
def inventory_report(
    export_format: str = Query(default="json", alias="format"),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("manager", "admin")
    )
):
    data = ReportService(db).inventory_report()

    return build_report_response(
        data=data,
        report_title="Складские остатки",
        current_user=current_user,
        date_from=None,
        date_to=None,
        export_format=export_format
    )
