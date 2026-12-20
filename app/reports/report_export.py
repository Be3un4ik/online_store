
import csv
import io
import json

from datetime import date, datetime
from decimal import Decimal
from typing import Any


def json_serializer(value: Any):
    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return float(value)

    raise TypeError(
        f"Тип {type(value).__name__} не поддерживается при экспорте"
    )


def export_to_json(data: list[dict]) -> str:
    return json.dumps(
        data,
        ensure_ascii=False,
        indent=4,
        default=json_serializer
    )


def export_to_csv(data: list[dict]) -> str:
    if not data:
        return ""

    output = io.StringIO(newline="")

    fieldnames = list(data[0].keys())

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        extrasaction="ignore"
    )

    writer.writeheader()

    for row in data:
        writer.writerow({
            key: (
                value.isoformat()
                if isinstance(value, (datetime, date))
                else float(value)
                if isinstance(value, Decimal)
                else value
            )
            for key, value in row.items()
        })

    # BOM помогает Excel корректно распознавать UTF-8.
    return "\ufeff" + output.getvalue()
