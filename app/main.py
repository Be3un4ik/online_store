from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from starlette.middleware.sessions import SessionMiddleware
from app.auth.dependencies import get_current_user
from app.models.user import UserAccount
from fastapi import Depends
from app.core.config import settings
from app.routers.auth import router as auth_router
from app.auth.permissions import require_roles
from app.routers.catalog import router as catalog_router
from app.routers.cart import router as cart_router
from app.routers.orders import router as orders_router
from app.routers import supplies
from app.routers import reviews

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    max_age=settings.SESSION_MAX_AGE,
    https_only=settings.SESSION_HTTPS_ONLY,
    same_site="lax"
)

app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(supplies.router)
app.include_router(reviews.router)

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
    return {"message": "Admin panel", "login": current_user.login}


@app.get("/manager")
def manager_page(
    current_user: UserAccount = Depends(
        require_roles("admin", "manager")
    )
):
    return {"message": "Manager panel", "login": current_user.login}


@app.get("/profile")
def customer_page(
    current_user: UserAccount = Depends(
        require_roles("customer")
    )
):
    return {"message": "Customer profile", "login": current_user.login}