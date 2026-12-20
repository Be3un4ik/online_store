
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.services.backup_service import BackupService


logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")


def scheduled_backup():
    try:
        backup_path = BackupService().create_backup()

        logger.info(
            "Автоматическая резервная копия создана: %s",
            backup_path.name
        )

    except Exception:
        logger.exception(
            "Ошибка автоматического резервного копирования"
        )


def start_backup_scheduler():
    if scheduler.running:
        return

    scheduler.add_job(
        scheduled_backup,
        trigger=CronTrigger(hour=2, minute=0),
        id="daily_database_backup",
        replace_existing=True,
        max_instances=1,
        coalesce=True
    )

    scheduler.start()

    logger.info(
        "Планировщик резервного копирования запущен. "
        "Ежедневное выполнение: 02:00 UTC"
    )


def stop_backup_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
