
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.responses import HTMLResponse
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.models.user import UserAccount

from app.auth.dependencies import get_current_user
from app.auth.permissions import require_roles

from app.routers.auth import router as auth_router
from app.routers.catalog import router as catalog_router
from app.routers.cart import router as cart_router
from app.routers.orders import router as orders_router
from app.routers import supplies, reviews, reports, backups

from app.services.backup_scheduler import (
    start_backup_scheduler,
    stop_backup_scheduler
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_backup_scheduler()

    try:
        yield
    finally:
        stop_backup_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
    lifespan=lifespan
)


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    max_age=settings.SESSION_MAX_AGE,
    https_only=settings.SESSION_HTTPS_ONLY,
    same_site="lax"
)


# Регистрация маршрутов
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(supplies.router)
app.include_router(reviews.router)
app.include_router(reports.router)
app.include_router(backups.router)


@app.get("/", response_class=HTMLResponse)
def index(
    current_user: UserAccount = Depends(get_current_user)
):
    return f"""
    <html>
        <head>
            <title>Online Store</title>
        </head>
        <body>
            <h1>Online Store</h1>
            <p>Добро пожаловать, {current_user.login}!</p>
        </body>
    </html>
    """


@app.get("/admin")
def admin_page(
    current_user: UserAccount = Depends(require_roles("admin"))
):
    return {
        "message": "Admin panel",
        "login": current_user.login
    }


@app.get("/manager")
def manager_page(
    current_user: UserAccount = Depends(
        require_roles("admin", "manager")
    )
):
    return {
        "message": "Manager panel",
        "login": current_user.login
    }


@app.get("/profile")
def customer_page(
    current_user: UserAccount = Depends(
        require_roles("customer")
    )
):
    return {
        "message": "Customer profile",
        "login": current_user.login
    }
