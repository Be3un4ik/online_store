
import sys
import json
import unittest
import traceback
import compileall
from pathlib import Path
from datetime import datetime, date, timezone
from decimal import Decimal
from collections import Counter


# ============================================================
# PROJECT PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

REPORT_JSON = BASE_DIR / "test_report.json"
REPORT_TXT = BASE_DIR / "test_report.txt"


# ============================================================
# IMPORTS
# ============================================================

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from fastapi.testclient import TestClient

from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.runtime.migration import MigrationContext

from app.main import app
from app.db.session import engine, SessionLocal

from app.reports.report_service import ReportService
from app.reports.report_export import export_to_csv, export_to_json


# ============================================================
# TEST RESULT COLLECTOR
# ============================================================

class AuditResult(unittest.TextTestResult):

    results = []

    def startTest(self, test):
        super().startTest(test)

    def addSuccess(self, test):
        super().addSuccess(test)
        self.results.append({
            "test": str(test),
            "status": "PASSED",
            "details": ""
        })

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.results.append({
            "test": str(test),
            "status": "FAILED",
            "details": self._exc_info_to_string(err, test)
        })

    def addError(self, test, err):
        super().addError(test, err)
        self.results.append({
            "test": str(test),
            "status": "ERROR",
            "details": self._exc_info_to_string(err, test)
        })

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.results.append({
            "test": str(test),
            "status": "SKIPPED",
            "details": reason
        })


# ============================================================
# FULL AUDIT
# ============================================================
def collect_registered_routes(routes):
    """Рекурсивно собирает маршруты, включая вложенные роутеры FastAPI."""
    collected = []

    for route in routes:
        if hasattr(route, "path") and hasattr(route, "methods"):
            collected.append(route)

        nested_router = getattr(route, "original_router", None)

        if nested_router is not None:
            nested_routes = getattr(nested_router, "routes", [])
            collected.extend(
                collect_registered_routes(nested_routes)
            )

    return collected

class OnlineStoreAudit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(
            app,
            raise_server_exceptions=False
        )

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    # --------------------------------------------------------
    # 1. APPLICATION
    # --------------------------------------------------------

    def test_01_application_import(self):
        self.assertIsNotNone(app)
        self.assertEqual(app.title, "Online Store")

    def test_02_application_routes(self):
        from app.main import app

        routes = collect_registered_routes(app.routes)

        self.assertGreaterEqual(
            len(routes),
            20,
            f"Зарегистрировано только {len(routes)} маршрутов"
        )

    def test_03_openapi_generation(self):
        schema = app.openapi()

        self.assertIsInstance(schema, dict)
        self.assertIn("paths", schema)
        self.assertGreater(len(schema["paths"]), 0)

    def test_04_required_route_groups(self):
        from app.main import app

        routes = collect_registered_routes(app.routes)

        paths = {
            route.path
            for route in routes
        }

        required_routes = {
            "/login",
            "/",
            "/admin",
            "/manager",
            "/profile",
            "/csrf-token",
            "/logout",
            "/change-password",
        }

        for route_path in required_routes:
            self.assertIn(
                route_path,
                paths,
                f"Маршрут отсутствует: {route_path}"
            )
    def test_05_python_compilation(self):
        result = compileall.compile_dir(
            str(BASE_DIR / "app"),
            quiet=1,
            force=True
        )

        self.assertTrue(
            result,
            "Ошибка компиляции Python-файлов приложения"
        )

        migrations = BASE_DIR / "migrations"

        if migrations.exists():
            result = compileall.compile_dir(
                str(migrations),
                quiet=1,
                force=True
            )
            self.assertTrue(result)

    # --------------------------------------------------------
    # 2. AUTHENTICATION AND SECURITY
    # --------------------------------------------------------

    def test_06_login_page(self):
        response = self.client.get("/login")

        self.assertEqual(
            response.status_code,
            200,
            response.text[:500]
        )

        self.assertIn(
            "text/html",
            response.headers.get("content-type", "")
        )

    def test_07_invalid_csrf_rejected(self):
        response = self.client.post(
            "/login",
            data={
                "login": "audit_invalid_user",
                "password": "invalid_password",
                "csrf_token": "invalid_token"
            }
        )

        self.assertEqual(
            response.status_code,
            403,
            "Неверный CSRF-токен не был отклонён"
        )

    def test_08_unauthorized_access(self):
        protected_paths = [
            "/",
            "/admin",
            "/manager",
            "/profile",
            "/csrf-token",
            "/reports/sales/products",
            "/reports/inventory",
            "/backups/"
        ]

        for path in protected_paths:
            response = self.client.get(path)

            self.assertEqual(
                response.status_code,
                401,
                f"{path}: ожидался HTTP 401, получен "
                f"{response.status_code}"
            )

    def test_09_backup_creation_requires_auth(self):
        response = self.client.post("/backups/create")

        self.assertEqual(
            response.status_code,
            401,
            "Создание резервной копии доступно без авторизации"
        )

    # --------------------------------------------------------
    # 3. DATABASE
    # --------------------------------------------------------

    def test_10_database_connection(self):
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT 1")
            ).scalar_one()

            self.assertEqual(result, 1)

    def test_11_database_is_postgresql(self):
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT current_database(), version()
                """)
            ).one()

        database_name = result[0]
        version = result[1]

        self.assertTrue(database_name)
        self.assertIn("PostgreSQL", version)

    def test_12_required_tables_exist(self):
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())

        required_tables = {
            "roles",
            "user_accounts",
            "customers",
            "addresses",
            "products",
            "categories",
            "orders",
            "order_items",
            "payments",
            "deliveries"
        }

        missing = required_tables - tables

        self.assertFalse(
            missing,
            f"Отсутствуют таблицы: {sorted(missing)}"
        )

    def test_13_primary_keys_exist(self):
        inspector = inspect(engine)

        tables = [
            "products",
            "orders",
            "order_items",
            "user_accounts",
            "customers"
        ]

        for table in tables:
            pk = inspector.get_pk_constraint(table)

            self.assertTrue(
                pk.get("constrained_columns"),
                f"У таблицы {table} отсутствует первичный ключ"
            )

    def test_14_foreign_keys_exist(self):
        inspector = inspect(engine)

        tables = [
            "products",
            "orders",
            "order_items",
            "payments",
            "deliveries"
        ]

        total_foreign_keys = 0

        for table in tables:
            total_foreign_keys += len(
                inspector.get_foreign_keys(table)
            )

        self.assertGreater(
            total_foreign_keys,
            0,
            "Не найдены внешние ключи"
        )

    # --------------------------------------------------------
    # 4. ALEMBIC
    # --------------------------------------------------------

    def test_15_alembic_revision(self):
        config = Config(str(BASE_DIR / "alembic.ini"))

        script = ScriptDirectory.from_config(config)

        expected_head = script.get_current_head()

        self.assertIsNotNone(
            expected_head,
            "Не найдена головная миграция"
        )

        with engine.connect() as connection:
            migration_context = MigrationContext.configure(
                connection
            )

            current_revision = (
                migration_context.get_current_revision()
            )

        self.assertEqual(
            current_revision,
            expected_head,
            (
                f"База данных отстаёт от миграций: "
                f"current={current_revision}, "
                f"head={expected_head}"
            )
        )

    # --------------------------------------------------------
    # 5. DATABASE FUNCTIONS AND TRIGGERS
    # --------------------------------------------------------

    def test_16_stock_functions_exist(self):
        required_functions = {
            "decrease_product_stock",
            "increase_product_stock",
            "restore_order_stock"
        }

        with engine.connect() as connection:
            rows = connection.execute(
                text("""
                    SELECT proname
                    FROM pg_proc
                    WHERE proname IN (
                        'decrease_product_stock',
                        'increase_product_stock',
                        'restore_order_stock'
                    )
                """)
            ).scalars().all()

        existing = set(rows)
        missing = required_functions - existing

        self.assertFalse(
            missing,
            f"Отсутствуют SQL-функции: {sorted(missing)}"
        )

    def test_17_stock_triggers_exist(self):
        required_triggers = {
            "order_item_stock_trigger",
            "order_cancel_stock_trigger"
        }

        with engine.connect() as connection:
            rows = connection.execute(
                text("""
                    SELECT tgname
                    FROM pg_trigger
                    WHERE NOT tgisinternal
                      AND tgname IN (
                        'order_item_stock_trigger',
                        'order_cancel_stock_trigger'
                      )
                """)
            ).scalars().all()

        existing = set(rows)
        missing = required_triggers - existing

        self.assertFalse(
            missing,
            f"Отсутствуют триггеры: {sorted(missing)}"
        )

    # --------------------------------------------------------
    # 6. REPORTS
    # --------------------------------------------------------

    def test_18_all_five_reports_execute(self):
        with SessionLocal() as db:

            service = ReportService(db)

            report_methods = [
                "sales_by_products",
                "sales_by_customers",
                "employee_performance",
                "supplier_purchases",
                "inventory_report"
            ]

            for method_name in report_methods:
                method = getattr(
                    service,
                    method_name,
                    None
                )

                self.assertTrue(
                    callable(method),
                    f"Отсутствует отчёт {method_name}"
                )

                result = method()

                self.assertIsInstance(
                    result,
                    list,
                    f"{method_name} должен возвращать list"
                )

                for row in result:
                    self.assertIsInstance(row, dict)

    # --------------------------------------------------------
    # 7. CSV AND JSON
    # --------------------------------------------------------

    def test_19_csv_export(self):
        data = [
            {
                "product": "Тестовый товар",
                "price": Decimal("125.50"),
                "quantity": 3
            }
        ]

        result = export_to_csv(data)

        self.assertIsInstance(result, str)
        self.assertTrue(result.startswith("\ufeff"))
        self.assertIn("Тестовый товар", result)
        self.assertIn("125.5", result)

    def test_20_json_export(self):
        data = [
            {
                "product": "Тестовый товар",
                "price": Decimal("125.50"),
                "created": datetime(
                    2026, 12, 20, tzinfo=timezone.utc
                ),
                "day": date(2026, 12, 20)
            }
        ]

        result = export_to_json(data)
        parsed = json.loads(result)

        self.assertEqual(
            parsed[0]["product"],
            "Тестовый товар"
        )

        self.assertEqual(
            parsed[0]["price"],
            125.5
        )

        self.assertEqual(
            parsed[0]["day"],
            "2026-12-20"
        )

    def test_21_empty_csv_export(self):
        result = export_to_csv([])

        self.assertEqual(result, "")

    # --------------------------------------------------------
    # 8. PROJECT FILES AND CONFIGURATION
    # --------------------------------------------------------

    def test_22_required_project_files(self):
        required_files = [
            "alembic.ini",
            "requirements.txt",
            ".env",
            ".env.example",
            "app/main.py",
            "app/core/config.py",
            "app/db/session.py",
            "app/services/order_service.py",
            "app/services/cart_service.py",
            "app/services/supply_service.py",
            "app/services/backup_service.py",
            "app/services/backup_scheduler.py",
            "app/reports/report_service.py",
            "app/reports/report_export.py",
            "app/routers/auth.py",
            "app/routers/orders.py",
            "app/routers/reports.py",
            "app/routers/backups.py"
        ]

        missing = [
            filename
            for filename in required_files
            if not (BASE_DIR / filename).is_file()
        ]

        self.assertFalse(
            missing,
            f"Не найдены файлы: {missing}"
        )

    def test_23_backup_service_import(self):
        from app.services.backup_service import BackupService

        service = BackupService()

        self.assertIsNotNone(service.backup_dir)

    def test_24_scheduler_import(self):
        from app.services.backup_scheduler import (
            start_backup_scheduler,
            stop_backup_scheduler
        )

        self.assertTrue(callable(start_backup_scheduler))
        self.assertTrue(callable(stop_backup_scheduler))

    def test_25_gitignore_contains_backup_rule(self):
        gitignore = BASE_DIR / ".gitignore"

        self.assertTrue(gitignore.exists())

        content = gitignore.read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "backups/*.dump",
            content
        )


# ============================================================
# REPORT GENERATION
# ============================================================

def save_reports(result):

    results = AuditResult.results

    counts = Counter(
        item["status"]
        for item in results
    )

    total = len(results)
    passed = counts["PASSED"]
    failed = counts["FAILED"]
    errors = counts["ERROR"]
    skipped = counts["SKIPPED"]

    report = {
        "project": "online_store",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "success_rate": (
                round(passed / total * 100, 2)
                if total else 0
            )
        },
        "results": results
    }

    REPORT_JSON.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    lines = [
        "=" * 65,
        "ONLINE STORE — FULL AUDIT REPORT",
        "=" * 65,
        "",
        f"Дата: {report['generated_at']}",
        f"Всего проверок: {total}",
        f"Успешно: {passed}",
        f"Ошибок: {failed}",
        f"Исключений: {errors}",
        f"Пропущено: {skipped}",
        f"Успешность: {report['summary']['success_rate']}%",
        "",
        "-" * 65,
        "РЕЗУЛЬТАТЫ",
        "-" * 65
    ]

    for item in results:
        lines.append(
            f"[{item['status']}] {item['test']}"
        )

        if item["details"]:
            lines.append(item["details"])

        lines.append("")

    lines.extend([
        "-" * 65,
        "ИТОГ",
        "-" * 65,
        (
            "ALL TESTS PASSED"
            if result.wasSuccessful()
            else "TESTS FAILED — REVIEW ERRORS"
        )
    ])

    REPORT_TXT.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("\n")
    print("=" * 65)
    print("ONLINE STORE — AUDIT SUMMARY")
    print("=" * 65)
    print(f"Всего проверок: {total}")
    print(f"Успешно:        {passed}")
    print(f"Ошибок:         {failed}")
    print(f"Исключений:     {errors}")
    print(f"Пропущено:      {skipped}")
    print(f"Успешность:     {report['summary']['success_rate']}%")
    print()
    print(f"JSON: {REPORT_JSON}")
    print(f"TXT:  {REPORT_TXT}")
    print("=" * 65)


# ============================================================
# RUNNER
# ============================================================

if __name__ == "__main__":

    AuditResult.results = []

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        OnlineStoreAudit
    )

    runner = unittest.TextTestRunner(
        verbosity=2,
        resultclass=AuditResult
    )

    result = runner.run(suite)

    save_reports(result)

    sys.exit(
        0 if result.wasSuccessful() else 1
    )
