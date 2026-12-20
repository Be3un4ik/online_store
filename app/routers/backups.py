
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.permissions import require_roles
from app.db.session import get_db
from app.models.user import UserAccount
from app.services.backup_service import BackupService


router = APIRouter(
    prefix="/backups",
    tags=["Backups"]
)


@router.post("/create")
def create_backup(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("admin")
    )
):
    try:
        backup_path = BackupService().create_backup()

        return {
            "message": "Резервная копия успешно создана",
            "filename": backup_path.name,
            "size_bytes": backup_path.stat().st_size
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка резервного копирования: {error}"
        )


@router.get("/")
def list_backups(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("admin")
    )
):
    backup_service = BackupService()

    backups = []

    for path in sorted(
        backup_service.backup_dir.glob("online_store_*.dump"),
        key=lambda item: item.stat().st_mtime,
        reverse=True
    ):
        backups.append({
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "created_at": path.stat().st_mtime
        })

    return {
        "count": len(backups),
        "backups": backups
    }


@router.delete("/{filename}")
def delete_backup(
    filename: str,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(
        require_roles("admin")
    )
):
    backup_service = BackupService()

    # Не допускаем обращения к файлам за пределами backups/.
    if Path(filename).name != filename:
        raise HTTPException(
            status_code=400,
            detail="Некорректное имя файла"
        )

    if not filename.startswith("online_store_") or not filename.endswith(".dump"):
        raise HTTPException(
            status_code=400,
            detail="Недопустимый формат резервной копии"
        )

    backup_path = backup_service.backup_dir / filename

    if not backup_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Резервная копия не найдена"
        )

    backup_path.unlink()

    return {
        "message": "Резервная копия удалена",
        "filename": filename
    }
