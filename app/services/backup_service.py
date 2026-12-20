import logging
import os
import shutil
import subprocess

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import settings


logger = logging.getLogger(__name__)


class BackupService:
    def __init__(self):
        project_root = Path(__file__).resolve().parents[2]
        self.backup_dir = project_root / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        self.retention_days = 7

    @staticmethod
    def _find_pg_dump() -> str:
        executable = shutil.which("pg_dump")

        if executable:
            return executable

        program_files = Path(
            os.environ.get("ProgramFiles", r"C:\Program Files")
        )

        postgres_dir = program_files / "PostgreSQL"

        candidates = []

        if postgres_dir.exists():
            for path in postgres_dir.glob("*/bin/pg_dump.exe"):
                candidates.append(path)

        if not candidates:
            raise FileNotFoundError(
                "pg_dump.exe не найден. Проверьте установку PostgreSQL."
            )

        candidates.sort(
            key=lambda path: path.parent.parent.name,
            reverse=True
        )

        return str(candidates[0])

    def create_backup(self) -> Path:
        database_url = make_url(settings.DATABASE_URL)

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_path = self.backup_dir / (
            f"online_store_{timestamp}.dump"
        )

        environment = os.environ.copy()

        if database_url.password:
            environment["PGPASSWORD"] = database_url.password

        command = [
            self._find_pg_dump(),
            "--host", database_url.host or "localhost",
            "--port", str(database_url.port or 5432),
            "--username", database_url.username or "",
            "--dbname", database_url.database or "",
            "--format", "custom",
            "--no-password",
            "--file", str(backup_path)
        ]

        try:
            result = subprocess.run(
                command,
                env=environment,
                capture_output=True,
                text=True,
                timeout=3600,
                check=False
            )

            if result.returncode != 0:
                raise RuntimeError(
                    result.stderr.strip()
                    or "Не удалось создать резервную копию"
                )

            if not backup_path.exists() or backup_path.stat().st_size == 0:
                raise RuntimeError(
                    "Создан пустой файл резервной копии"
                )

            logger.info(
                "Резервная копия создана: %s",
                backup_path
            )

            self.remove_old_backups()

            return backup_path

        except Exception:
            if backup_path.exists():
                backup_path.unlink()

            logger.exception(
                "Ошибка создания резервной копии"
            )
            raise

    def remove_old_backups(self) -> int:
        expiration_date = (
            datetime.now(timezone.utc)
            - timedelta(days=self.retention_days)
        )

        removed_count = 0

        for backup in self.backup_dir.glob("online_store_*.dump"):
            modified_at = datetime.fromtimestamp(
                backup.stat().st_mtime,
                tz=timezone.utc
            )

            if modified_at < expiration_date:
                backup.unlink()
                removed_count += 1

                logger.info(
                    "Удалена старая резервная копия: %s",
                    backup
                )

        return removed_count
